"""
综合测评核心计算引擎
================================================================
依据：南京师大地理科学学院 2024 级综测细则
公式：综测得分 = 思想品德 × 10% + 专业学习 × 70% + 身心素质 × 5% + 能力素质 × 15%

计分与排行榜优先使用 score_sql 中的 CTE / 窗口函数 SQL，减少 N+1 查询。
================================================================
"""
from typing import Any

from psycopg2.extras import RealDictCursor
from psycopg2.extensions import connection as PsycopgConnection

from app.services.score_sql import (
    fetch_all_module_scores_sql,
    fetch_module_items_json,
    fetch_single_module_score_sql,
    fetch_term_leaderboard_sql,
)


def _module_row_to_dict(row: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "module_code": row["module_code"],
        "module_name": row["module_name"],
        "weight": float(row["weight"]),
        "base_score": float(row["base_score"]),
        "raw_add": float(row["raw_add"]),
        "raw_minus": float(row["raw_minus"]),
        "final_score": float(row["final_score"]),
        "max_score": float(row["max_score"]),
        "items": items,
    }


def compute_module_score(
    conn: PsycopgConnection,
    student_id: int,
    term_id: int,
    module_code: str,
) -> dict[str, Any]:
    """
    计算单个模块的得分（聚合用 SQL；明细用 json_agg）。

    返回:
        {
            "module_code": str,
            "module_name": str,
            "weight": float,
            "base_score": float,
            "raw_add": float,
            "raw_minus": float,
            "final_score": float,
            "max_score": float,
            "items": [...],
        }
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT id, code, name, weight, base_score, max_score
            FROM evaluation_modules
            WHERE code = %s
            """,
            (module_code,),
        )
        module = cur.fetchone()

    if not module:
        return {
            "module_code": module_code,
            "module_name": "未知模块",
            "weight": 0.0,
            "base_score": 0.0,
            "raw_add": 0.0,
            "raw_minus": 0.0,
            "final_score": 0.0,
            "max_score": 100.0,
            "items": [],
        }

    row = fetch_single_module_score_sql(conn, student_id, term_id, module["id"])
    if not row:
        return {
            "module_code": module_code,
            "module_name": "未知模块",
            "weight": 0.0,
            "base_score": 0.0,
            "raw_add": 0.0,
            "raw_minus": 0.0,
            "final_score": 0.0,
            "max_score": 100.0,
            "items": [],
        }

    if module_code == "academic":
        gpa = float(row["raw_add"])
        items = [
            {
                "category_name": "平均学分绩",
                "score": gpa,
                "is_deduction": False,
            }
        ]
    else:
        items = fetch_module_items_json(conn, student_id, term_id, module["id"])

    return _module_row_to_dict(row, items)


def compute_total_score(
    conn: PsycopgConnection,
    student_id: int,
    term_id: int,
) -> dict[str, Any]:
    """
    计算某学生在某学期的综测总分（四模块一次 SQL 聚合 + 各模块 json_agg 明细）。
    """
    rows = fetch_all_module_scores_sql(conn, student_id, term_id)
    modules: list[dict[str, Any]] = []
    weighted_total = 0.0

    for row in rows:
        if row["module_code"] == "academic":
            items = [
                {
                    "category_name": "平均学分绩",
                    "score": float(row["raw_add"]),
                    "is_deduction": False,
                }
            ]
        else:
            items = fetch_module_items_json(conn, student_id, term_id, row["module_id"])

        m = _module_row_to_dict(row, items)
        modules.append(m)
        weighted_total += m["final_score"] * m["weight"]

    return {
        "student_id": student_id,
        "term_id": term_id,
        "modules": modules,
        "weighted_total": round(weighted_total, 2),
    }


def compute_term_leaderboard(
    conn: PsycopgConnection,
    term_id: int,
) -> list[dict[str, Any]]:
    """
    计算指定学期的排行榜（单条 SQL：CTE 汇总 + 加权 + 按专业 RANK）。
    """
    return fetch_term_leaderboard_sql(conn, term_id)
