"""管理员端 API"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from psycopg2.extras import RealDictCursor
from psycopg2.extensions import connection as PsycopgConnection

from app.api.deps import require_admin
from app.db.session import get_db
from app.models import ReviewAction, SubmissionStatus, User
from app.schemas.score import (
    CategoryOut,
    CategoryUpdate,
    GpaUpdate,
    ReviewCreate,
    SubmissionOut,
)

router = APIRouter(prefix="/admin", tags=["admin"])


# ============================================================================
# 共用 SQL 片段
# ============================================================================
_SUBMISSION_LIST_SQL = """
    SELECT
        s.id, s.student_id, s.term_id, s.category_id, s.level::text AS level,
        s.title, s.description, s.requested_score, s.proof_url, s.status,
        s.is_deduction, s.created_at, s.updated_at,
        t.display_name AS term_name,
        c.name AS category_name,
        m.name AS module_name,
        sm.name AS sub_module_name,
        u.full_name AS student_name,
        u.student_id AS student_no
    FROM score_submissions s
    JOIN evaluation_terms t ON t.id = s.term_id
    JOIN score_categories c ON c.id = s.category_id
    JOIN evaluation_modules m ON m.id = c.module_id
    LEFT JOIN evaluation_sub_modules sm ON sm.id = c.sub_module_id
    JOIN users u ON u.id = s.student_id
"""


def _row_to_submission_out(row: dict) -> dict:
    """注意：这里返回 dict（包含学生姓名等额外字段）"""
    return {
        "id": row["id"],
        "term_id": row["term_id"],
        "term_name": row.get("term_name") or "",
        "category_id": row["category_id"],
        "category_name": row.get("category_name") or "",
        "module_name": row.get("module_name"),
        "sub_module_name": row.get("sub_module_name"),
        "level": str(row.get("level") or "none"),
        "title": row["title"],
        "description": row.get("description"),
        "requested_score": float(row["requested_score"]),
        "proof_url": row.get("proof_url"),
        "status": str(row["status"]),
        "is_deduction": bool(row.get("is_deduction", False)),
        "created_at": row["created_at"],
        "student_name": row.get("student_name"),
        "student_no": row.get("student_no"),
    }


# ============================================================================
# 待审核申报
# ============================================================================
@router.get("/reviews/pending")
def list_pending_submissions(
    term_id: int | None = Query(default=None),
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    sql = _SUBMISSION_LIST_SQL + " WHERE s.status = 'pending'::submissionstatus"
    params: list = []
    if term_id is not None:
        sql += " AND s.term_id = %s"
        params.append(term_id)
    sql += " ORDER BY s.created_at ASC"

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, tuple(params))
        rows = cur.fetchall()
    return [_row_to_submission_out(dict(r)) for r in rows]


# ============================================================================
# 审核操作
# ============================================================================
@router.post("/reviews/{submission_id}")
def review_submission(
    submission_id: int,
    payload: ReviewCreate,
    conn: PsycopgConnection = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT id, status FROM score_submissions WHERE id = %s",
            (submission_id,),
        )
        sub = cur.fetchone()
        if not sub:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
        if str(sub["status"]) != SubmissionStatus.pending.value:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Submission already reviewed")
        if payload.action not in {ReviewAction.approved.value, ReviewAction.rejected.value}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Action must be approved or rejected")

        new_status = (
            SubmissionStatus.approved.value
            if payload.action == ReviewAction.approved.value
            else SubmissionStatus.rejected.value
        )
        cur.execute(
            """
            UPDATE score_submissions
            SET status = %s::submissionstatus, updated_at = NOW()
            WHERE id = %s
            """,
            (new_status, submission_id),
        )
        cur.execute(
            """
            INSERT INTO submission_reviews (submission_id, reviewer_id, action, comment)
            VALUES (%s, %s, %s::reviewaction, %s)
            """,
            (submission_id, current_admin.id, payload.action, payload.comment),
        )
    conn.commit()
    return {"message": "Review submitted successfully"}


# ============================================================================
# 加分项管理
# ============================================================================
@router.get("/categories", response_model=list[CategoryOut])
def list_categories_for_admin(
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                c.id, c.module_id, c.sub_module_id, c.name, c.level::text AS level,
                c.level_score, c.max_score, c.is_deduction, c.description, c.display_order,
                m.name AS module_name,
                sm.name AS sub_module_name
            FROM score_categories c
            JOIN evaluation_modules m ON m.id = c.module_id
            LEFT JOIN evaluation_sub_modules sm ON sm.id = c.sub_module_id
            ORDER BY m.display_order, sm.display_order, c.display_order, c.id
            """
        )
        rows = cur.fetchall()
    return [CategoryOut(**dict(r)) for r in rows]


@router.put("/categories/{category_id}")
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id FROM score_categories WHERE id = %s", (category_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")

        update_fields = []
        update_values = []
        if payload.name is not None:
            update_fields.append("name = %s")
            update_values.append(payload.name)
        if payload.level_score is not None:
            update_fields.append("level_score = %s")
            update_values.append(payload.level_score)
        if payload.max_score is not None:
            update_fields.append("max_score = %s")
            update_values.append(payload.max_score)
        if payload.description is not None:
            update_fields.append("description = %s")
            update_values.append(payload.description)
        if payload.is_deduction is not None:
            update_fields.append("is_deduction = %s")
            update_values.append(payload.is_deduction)

        if not update_fields:
            return {"message": "No fields to update"}

        update_values.append(category_id)
        query = f"UPDATE score_categories SET {', '.join(update_fields)} WHERE id = %s"
        cur.execute(query, tuple(update_values))
    conn.commit()
    return {"message": "Category updated successfully"}


# ============================================================================
# 学期管理
# ============================================================================
@router.get("/terms")
def list_terms_for_admin(
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            "SELECT id, academic_year, term_number, display_name FROM evaluation_terms ORDER BY id DESC"
        )
        rows = cur.fetchall()
    return [dict(r) for r in rows]


# ============================================================================
# 学分绩管理（管理员录入/修改）
# ============================================================================
@router.post("/gpa")
def upsert_gpa(
    payload: GpaUpdate,
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            INSERT INTO student_gpa_records (student_id, term_id, gpa, total_credits, remarks)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (student_id, term_id) DO UPDATE SET
                gpa = EXCLUDED.gpa,
                total_credits = EXCLUDED.total_credits,
                remarks = EXCLUDED.remarks,
                updated_at = NOW()
            """,
            (payload.student_id, payload.term_id, payload.gpa, payload.total_credits, payload.remarks),
        )
    conn.commit()
    return {"message": "GPA updated"}


@router.get("/gpa/{term_id}")
def list_gpa_for_term(
    term_id: int,
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                g.id, g.student_id, g.term_id, g.gpa, g.total_credits, g.remarks, g.updated_at,
                u.full_name AS student_name, u.student_id AS student_no, u.class_name
            FROM student_gpa_records g
            JOIN users u ON u.id = g.student_id
            WHERE g.term_id = %s
            ORDER BY u.student_id ASC
            """,
            (term_id,),
        )
        rows = cur.fetchall()
    return [dict(r) for r in rows]


@router.get("/students")
def list_students(
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT id, student_id, full_name, class_name
            FROM users
            WHERE role = 'student'::userrole
            ORDER BY student_id ASC
            """
        )
        rows = cur.fetchall()
    return [dict(r) for r in rows]
