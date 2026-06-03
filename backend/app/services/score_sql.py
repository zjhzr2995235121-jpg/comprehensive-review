"""
综测计分 / 排行榜 —— 复杂 SQL（CTE、聚合、窗口函数）

将模块分与学期排行榜尽量在一次或少量查询中完成，替代按学生循环的 N+1 查询。
"""
from typing import Any

from psycopg2.extensions import connection as PsycopgConnection
from psycopg2.extras import RealDictCursor

from app.seed import DEMO_STUDENT_USERNAMES

# ---------------------------------------------------------------------------
# 学期排行榜：CTE 汇总申报 → 模块分 → 加权总分 → 按专业 RANK()
# ---------------------------------------------------------------------------
_LEADERBOARD_SQL_TEMPLATE = """
WITH submission_sums AS (
    SELECT
        s.student_id,
        c.module_id,
        COALESCE(SUM(s.requested_score) FILTER (WHERE s.is_deduction), 0) AS raw_minus,
        COALESCE(SUM(s.requested_score) FILTER (WHERE NOT s.is_deduction), 0) AS raw_add
    FROM score_submissions s
    INNER JOIN score_categories c ON c.id = s.category_id
    WHERE s.term_id = %(term_id)s
      AND s.status = 'approved'::submissionstatus
    GROUP BY s.student_id, c.module_id
),
module_scores AS (
    SELECT
        u.id AS student_id,
        m.code AS module_code,
        m.weight,
        CASE
            WHEN m.code = 'academic' THEN
                LEAST(COALESCE(g.gpa, 0)::double precision, m.max_score)
            ELSE
                GREATEST(
                    0::double precision,
                    LEAST(
                        m.base_score
                        + COALESCE(ss.raw_add, 0)
                        - COALESCE(ss.raw_minus, 0),
                        m.max_score
                    )
                )
        END AS final_score
    FROM users u
    CROSS JOIN evaluation_modules m
    LEFT JOIN submission_sums ss
        ON ss.student_id = u.id AND ss.module_id = m.id
    LEFT JOIN student_gpa_records g
        ON g.student_id = u.id
       AND g.term_id = %(term_id)s
       AND m.code = 'academic'
    WHERE u.role = 'student'::userrole
      {demo_filter}
),
weighted AS (
    SELECT
        ms.student_id,
        ROUND(SUM(ms.final_score * ms.weight)::numeric, 2)::double precision AS total_score,
        ROUND(MAX(ms.final_score) FILTER (WHERE ms.module_code = 'moral')::numeric, 2)::double precision
            AS moral_score,
        ROUND(MAX(ms.final_score) FILTER (WHERE ms.module_code = 'academic')::numeric, 2)::double precision
            AS academic_score,
        ROUND(MAX(ms.final_score) FILTER (WHERE ms.module_code = 'physical')::numeric, 2)::double precision
            AS physical_score,
        ROUND(MAX(ms.final_score) FILTER (WHERE ms.module_code = 'ability')::numeric, 2)::double precision
            AS ability_score
    FROM module_scores ms
    GROUP BY ms.student_id
),
ranked AS (
    SELECT
        u.id AS student_id,
        u.student_id AS student_no,
        u.full_name AS student_name,
        u.class_name,
        u.major,
        w.total_score,
        COALESCE(w.moral_score, 0)::double precision AS moral_score,
        COALESCE(w.academic_score, 0)::double precision AS academic_score,
        COALESCE(w.physical_score, 0)::double precision AS physical_score,
        COALESCE(w.ability_score, 0)::double precision AS ability_score,
        COALESCE(NULLIF(TRIM(u.major), ''), '（未填写专业）') AS major_group,
        RANK() OVER (
            PARTITION BY COALESCE(NULLIF(TRIM(u.major), ''), '（未填写专业）')
            ORDER BY w.total_score DESC, u.id ASC
        )::integer AS major_rank
    FROM users u
    INNER JOIN weighted w ON w.student_id = u.id
    WHERE u.role = 'student'::userrole
      {demo_filter}
)
SELECT
    student_id,
    student_no,
    student_name,
    class_name,
    major,
    moral_score,
    academic_score,
    physical_score,
    ability_score,
    total_score,
    major_rank
FROM ranked
ORDER BY
    (major_group = '（未填写专业）'),
    major_group,
    major_rank,
    student_id
"""

# ---------------------------------------------------------------------------
# 单学生四模块得分（CTE + FILTER 聚合 + CASE 封顶）
# ---------------------------------------------------------------------------
_ALL_MODULES_FOR_STUDENT_SQL = """
WITH submission_sums AS (
    SELECT
        c.module_id,
        COALESCE(SUM(s.requested_score) FILTER (WHERE s.is_deduction), 0) AS raw_minus,
        COALESCE(SUM(s.requested_score) FILTER (WHERE NOT s.is_deduction), 0) AS raw_add
    FROM score_submissions s
    INNER JOIN score_categories c ON c.id = s.category_id
    WHERE s.student_id = %(student_id)s
      AND s.term_id = %(term_id)s
      AND s.status = 'approved'::submissionstatus
    GROUP BY c.module_id
)
SELECT
    m.id AS module_id,
    m.code AS module_code,
    m.name AS module_name,
    m.weight,
    m.base_score,
    m.max_score,
    CASE
        WHEN m.code = 'academic' THEN COALESCE(g.gpa, 0)::double precision
        ELSE COALESCE(ss.raw_add, 0)::double precision
    END AS raw_add,
    CASE
        WHEN m.code = 'academic' THEN 0::double precision
        ELSE COALESCE(ss.raw_minus, 0)::double precision
    END AS raw_minus,
    CASE
        WHEN m.code = 'academic' THEN
            LEAST(COALESCE(g.gpa, 0)::double precision, m.max_score)
        ELSE
            GREATEST(
                0::double precision,
                LEAST(
                    m.base_score
                    + COALESCE(ss.raw_add, 0)
                    - COALESCE(ss.raw_minus, 0),
                    m.max_score
                )
            )
    END AS final_score
FROM evaluation_modules m
LEFT JOIN submission_sums ss ON ss.module_id = m.id
LEFT JOIN student_gpa_records g
    ON g.student_id = %(student_id)s
   AND g.term_id = %(term_id)s
   AND m.code = 'academic'
WHERE m.code IN ('moral', 'academic', 'physical', 'ability')
ORDER BY m.display_order, m.id
"""

# ---------------------------------------------------------------------------
# 单学生单模块：申报明细（JSON 聚合，用于 breakdown 展示）
# ---------------------------------------------------------------------------
_MODULE_ITEMS_JSON_SQL = """
SELECT COALESCE(
    json_agg(
        json_build_object(
            'submission_id', s.id,
            'title', s.title,
            'category_name', c.name,
            'sub_module_name', sm.name,
            'level', s.level::text,
            'score', s.requested_score,
            'is_deduction', s.is_deduction
        )
        ORDER BY s.created_at ASC
    ),
    '[]'::json
) AS items
FROM score_submissions s
INNER JOIN score_categories c ON c.id = s.category_id
LEFT JOIN evaluation_sub_modules sm ON sm.id = c.sub_module_id
WHERE s.student_id = %(student_id)s
  AND s.term_id = %(term_id)s
  AND c.module_id = %(module_id)s
  AND s.status = 'approved'::submissionstatus
"""

# ---------------------------------------------------------------------------
# 单模块元数据 + 同学期汇总（用于只查一个 module_code 的接口）
# ---------------------------------------------------------------------------
_SINGLE_MODULE_SCORE_SQL = """
WITH submission_sums AS (
    SELECT
        COALESCE(SUM(s.requested_score) FILTER (WHERE s.is_deduction), 0) AS raw_minus,
        COALESCE(SUM(s.requested_score) FILTER (WHERE NOT s.is_deduction), 0) AS raw_add
    FROM score_submissions s
    INNER JOIN score_categories c ON c.id = s.category_id
    WHERE s.student_id = %(student_id)s
      AND s.term_id = %(term_id)s
      AND c.module_id = %(module_id)s
      AND s.status = 'approved'::submissionstatus
)
SELECT
    m.id AS module_id,
    m.code AS module_code,
    m.name AS module_name,
    m.weight,
    m.base_score,
    m.max_score,
    CASE
        WHEN m.code = 'academic' THEN COALESCE(g.gpa, 0)::double precision
        ELSE COALESCE((SELECT raw_add FROM submission_sums), 0)::double precision
    END AS raw_add,
    CASE
        WHEN m.code = 'academic' THEN 0::double precision
        ELSE COALESCE((SELECT raw_minus FROM submission_sums), 0)::double precision
    END AS raw_minus,
    CASE
        WHEN m.code = 'academic' THEN
            LEAST(COALESCE(g.gpa, 0)::double precision, m.max_score)
        ELSE
            GREATEST(
                0::double precision,
                LEAST(
                    m.base_score
                    + COALESCE((SELECT raw_add FROM submission_sums), 0)
                    - COALESCE((SELECT raw_minus FROM submission_sums), 0),
                    m.max_score
                )
            )
    END AS final_score
FROM evaluation_modules m
LEFT JOIN student_gpa_records g
    ON g.student_id = %(student_id)s
   AND g.term_id = %(term_id)s
   AND m.code = 'academic'
WHERE m.id = %(module_id)s
"""


def _demo_filter_sql(param_prefix: str = "u") -> tuple[str, dict[str, Any]]:
    """生成演示账号排除子句与命名参数字典。"""
    if not DEMO_STUDENT_USERNAMES:
        return "", {}
    placeholders = ", ".join(f"%(demo_{i})s" for i in range(len(DEMO_STUDENT_USERNAMES)))
    clause = f"AND {param_prefix}.username NOT IN ({placeholders})"
    params = {f"demo_{i}": name for i, name in enumerate(DEMO_STUDENT_USERNAMES)}
    return clause, params


def fetch_term_leaderboard_sql(conn: PsycopgConnection, term_id: int) -> list[dict[str, Any]]:
    """一条 SQL 完成：模块分聚合 → 加权总分 → 专业内 RANK。"""
    demo_clause, demo_params = _demo_filter_sql("u")
    sql = _LEADERBOARD_SQL_TEMPLATE.format(demo_filter=demo_clause)
    params: dict[str, Any] = {"term_id": term_id, **demo_params}
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(r) for r in cur.fetchall() or []]


def fetch_all_module_scores_sql(
    conn: PsycopgConnection,
    student_id: int,
    term_id: int,
) -> list[dict[str, Any]]:
    """一条 SQL 返回四模块的 raw_add/raw_minus/final_score 等。"""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            _ALL_MODULES_FOR_STUDENT_SQL,
            {"student_id": student_id, "term_id": term_id},
        )
        return [dict(r) for r in cur.fetchall() or []]


def fetch_module_items_json(
    conn: PsycopgConnection,
    student_id: int,
    term_id: int,
    module_id: int,
) -> list[dict[str, Any]]:
    """json_agg 拉取单模块已通过申报明细。"""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            _MODULE_ITEMS_JSON_SQL,
            {"student_id": student_id, "term_id": term_id, "module_id": module_id},
        )
        row = cur.fetchone()
    if not row or row["items"] is None:
        return []
    items = row["items"]
    if isinstance(items, list):
        return items
    return []


def fetch_single_module_score_sql(
    conn: PsycopgConnection,
    student_id: int,
    term_id: int,
    module_id: int,
) -> dict[str, Any] | None:
    """单模块得分汇总（子查询 + FILTER 聚合）。"""
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            _SINGLE_MODULE_SCORE_SQL,
            {"student_id": student_id, "term_id": term_id, "module_id": module_id},
        )
        row = cur.fetchone()
    return dict(row) if row else None
