"""
Admin-only natural language to read-only PostgreSQL SELECT.

Uses OpenAI-compatible Chat Completions; validates SQL with sqlparse and wraps with LIMIT.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import sqlparse
from openai import OpenAI
from psycopg2.extras import RealDictCursor

from app.core.config import settings
from app.db.session import connect_db

# Path: backend/app/services/nl_sql.py -> backend/
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
_DDL_FILE = _BACKEND_ROOT / "alembic" / "versions" / "0001_init_tables.sql"

_EXTRA_ENUM_HINT = """
相关枚举（与 DDL 一致）:
- userrole: 'student', 'admin'
- submissionstatus: 'pending', 'approved', 'rejected'
- reviewaction: 'approved', 'rejected'
- awardlevel: 'national', 'provincial', 'school', 'department', 'none'
比较枚举列时使用 CAST，例如: status = 'approved'::submissionstatus
"""

_SYSTEM_PROMPT_TEMPLATE = """你是 PostgreSQL 只读查询助手。用户会用中文描述统计或查询需求。

硬性规则（违反则回答无效）:
1. 只输出一条 SQL 语句，且必须是 SELECT（可用 WITH … SELECT）。
2. 不要使用 INSERT/UPDATE/DELETE/DROP/ALTER/TRUNCATE/GRANT/CREATE/COPY 等。
3. 不要使用 FOR UPDATE / FOR SHARE。
4. 不要使用 SELECT INTO。
5. 不要输出解释、Markdown 标题或多余文字；只允许纯 SQL，或放在唯一一个 ```sql 代码块``` 内。
6. 使用下面提供的真实表名与列名，不要臆造列。
7. 如需限制行数，可写 LIMIT；服务端仍会再包一层 LIMIT 作为上限。
8. 用户提到多个姓名/实体进行比较时，SQL 应查出所有相关对象（如 WHERE full_name IN ('甲','乙')），不要用 LIMIT 1 只返回一行。

数据库 DDL 摘要:
{ddl}

{enum_hint}
"""

_SUMMARY_SYSTEM_PROMPT = """你是数据分析助手。根据用户的中文问题和数据库查询结果，用简洁清晰的中文直接回答用户。

规则：
1. 只依据查询结果作答，不要编造未出现在结果中的姓名、数字或结论。
2. 若结果为空或少于用户提到的人数/项数，如实说明（例如只查到一人、另一人无记录）。
3. 比较类问题（谁更高、哪个多）必须对结果中出现的所有人/项逐一说明，并给出明确结论。
4. 不要输出 SQL，不要用 Markdown 标题；用一两段话或简短分点即可。
"""

_SUMMARY_MAX_ROWS = 80


def _load_ddl_snippet(max_chars: int = 14_000) -> str:
    if not _DDL_FILE.is_file():
        return "-- DDL file not found; use information_schema only."
    text = _DDL_FILE.read_text(encoding="utf-8")
    if len(text) > max_chars:
        return text[:max_chars] + "\n-- … truncated …"
    return text


def build_system_prompt() -> str:
    return _SYSTEM_PROMPT_TEMPLATE.format(
        ddl=_load_ddl_snippet(),
        enum_hint=_EXTRA_ENUM_HINT,
    )


def extract_sql(assistant_text: str) -> str:
    text = (assistant_text or "").strip()
    m = re.search(r"```(?:sql)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text


def _strip_trailing_semicolon(sql: str) -> str:
    s = sql.strip()
    if s.endswith(";"):
        s = s[:-1].strip()
    return s


def _ensure_single_select_statement(sql: str) -> str:
    inner = _strip_trailing_semicolon(sql)
    if not inner:
        raise ValueError("生成的 SQL 为空")

    # Explicit multi-statement guard (semicolon inside)
    parts = [p.strip() for p in inner.split(";") if p.strip()]
    if len(parts) > 1:
        raise ValueError("仅允许单条 SQL 语句，不能包含多个分号语句")

    parsed = sqlparse.parse(inner)
    if not parsed:
        raise ValueError("无法解析 SQL")

    if len(parsed) > 1:
        raise ValueError("仅允许单条 SQL 语句")

    stmt = parsed[0]
    stmt_type = stmt.get_type()

    if stmt_type not in ("SELECT", "UNKNOWN"):
        raise ValueError(f"只允许 SELECT（含 WITH），当前解析类型为: {stmt_type}")

    # sqlparse 对部分 WITH/SELECT 返回 UNKNOWN，用前缀兜底
    if stmt_type == "UNKNOWN":
        prefix = inner.lstrip().upper()
        if not (prefix.startswith("SELECT") or prefix.startswith("WITH")):
            raise ValueError("只允许 WITH … SELECT 或 SELECT 开头的查询")

    lower = inner.lower()
    banned = [
        r"\bfor\s+update\b",
        r"\bfor\s+share\b",
        r"\binto\s+table\b",
        r"\bcopy\s+",
        r"\bpg_sleep\s*\(",
    ]
    for pat in banned:
        if re.search(pat, lower):
            raise ValueError(f"SQL 包含禁止构造（模式 {pat!r}）")

    forbidden_kw = (
        " insert ",
        " update ",
        " delete ",
        " drop ",
        " alter ",
        " truncate ",
        " create ",
        " grant ",
        " revoke ",
        " execute ",
        " call ",
    )
    padded = f" {lower} "
    for kw in forbidden_kw:
        if kw in padded:
            raise ValueError(f"SQL 包含禁止关键字: {kw.strip()}")

    return inner


def wrap_with_limit(inner_sql: str, limit: int) -> str:
    inner = _strip_trailing_semicolon(inner_sql)
    return f"SELECT * FROM (\n{inner}\n) AS _nl_query_sub LIMIT {int(limit)}"


def _json_safe(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).decode("utf-8", errors="replace")
    return str(value)


def _openai_client() -> OpenAI:
    if not settings.llm_api_key:
        raise RuntimeError("LLM API key not configured")
    return OpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url.rstrip("/") or None,
    )


def _call_llm(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.1,
    timeout: float = 120.0,
) -> str:
    client = _openai_client()
    completion = client.chat.completions.create(
        model=settings.llm_model,
        messages=messages,
        temperature=temperature,
        timeout=timeout,
    )
    choices = completion.choices or []
    if not choices:
        raise RuntimeError("LLM 返回无 choices")
    content = choices[0].message.content
    if not content or not str(content).strip():
        raise RuntimeError("LLM 返回空内容")
    return str(content)


def call_llm_chat(user_question: str, timeout: float = 120.0) -> str:
    return _call_llm(
        [
            {"role": "system", "content": build_system_prompt()},
            {"role": "user", "content": user_question.strip()},
        ],
        timeout=timeout,
    )


def _format_results_for_llm(columns: list[str], rows: list[dict[str, Any]]) -> str:
    total = len(rows)
    shown = rows[:_SUMMARY_MAX_ROWS]
    payload: dict[str, Any] = {
        "columns": columns,
        "rows": shown,
        "row_count": total,
    }
    if total > len(shown):
        payload["note"] = f"仅展示前 {len(shown)} 行，共 {total} 行"
    return json.dumps(payload, ensure_ascii=False, indent=2)


def summarize_query_result(
    question: str,
    columns: list[str],
    rows: list[dict[str, Any]],
    timeout: float = 90.0,
) -> str:
    """将 SQL 查询结果译为面向用户的自然语言回答。"""
    user_content = (
        f"用户问题：{question.strip()}\n\n"
        f"查询结果（JSON）：\n{_format_results_for_llm(columns, rows)}"
    )
    try:
        return _call_llm(
            [
                {"role": "system", "content": _SUMMARY_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.3,
            timeout=timeout,
        ).strip()
    except Exception:
        if not rows:
            return "查询未返回任何数据，无法比较或统计。请确认姓名、学期等条件是否在库中存在。"
        return "查询已完成，但未能生成文字说明，请稍后重试。"


def validate_and_wrap(generated_sql: str) -> tuple[str, str]:
    """Returns (validated_inner_sql, wrapped_sql)."""
    inner = _ensure_single_select_statement(generated_sql)
    wrapped = wrap_with_limit(inner, settings.nl_sql_max_rows)
    return inner, wrapped


def execute_readonly_select(wrapped_sql: str) -> tuple[list[str], list[dict[str, Any]]]:
    conn = connect_db()
    columns: list[str] = []
    rows_out: list[dict[str, Any]] = []
    try:
        conn.autocommit = False
        timeout_ms = settings.nl_sql_statement_timeout_ms
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            if timeout_ms and timeout_ms > 0:
                cur.execute("SET LOCAL statement_timeout = %s", (f"{timeout_ms}ms",))
            cur.execute(wrapped_sql)
            if cur.description:
                columns = [d[0] for d in cur.description]
            raw_rows = cur.fetchall() or []
            for r in raw_rows:
                row_dict = {k: _json_safe(r[k]) for k in r}
                rows_out.append(row_dict)
        conn.rollback()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return columns, rows_out


def run_nl_query_pipeline(question: str, dry_run: bool) -> dict[str, Any]:
    raw = call_llm_chat(question)
    generated = extract_sql(raw)
    inner, wrapped = validate_and_wrap(generated)

    out: dict[str, Any] = {
        "generated_sql": generated,
        "validated_sql": inner,
        "executed_sql": wrapped,
        "columns": None,
        "rows": None,
        "row_count": None,
        "answer": None,
    }

    if dry_run:
        return out

    columns, rows = execute_readonly_select(wrapped)
    out["columns"] = columns
    out["rows"] = rows
    out["row_count"] = len(rows)
    out["answer"] = summarize_query_result(question, columns, rows)
    return out
