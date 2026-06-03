"""学生端 API"""
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from psycopg2.extras import RealDictCursor
from psycopg2.extensions import connection as PsycopgConnection

from app.api.deps import require_student
from app.db.session import get_db
from app.models import User
from app.schemas.score import (
    CategoryOut,
    SubmissionCreate,
    SubmissionOut,
    TermOut,
)

router = APIRouter(prefix="/student", tags=["student"])
UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent.parent / "uploads" / "proofs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024


# ----------------------------------------------------------------------------
# 学期列表
# ----------------------------------------------------------------------------
@router.get("/terms", response_model=list[TermOut])
def get_terms(conn: PsycopgConnection = Depends(get_db), _: User = Depends(require_student)):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id, display_name FROM evaluation_terms ORDER BY id DESC")
        rows = cur.fetchall()
    return [TermOut(**dict(r)) for r in rows]


# ----------------------------------------------------------------------------
# 加分项字典（带模块/子模块/等级，用于学生表单下拉框）
# ----------------------------------------------------------------------------
@router.get("/categories", response_model=list[CategoryOut])
def get_categories(conn: PsycopgConnection = Depends(get_db), _: User = Depends(require_student)):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                c.id, c.module_id, c.sub_module_id, c.name, c.level::text AS level,
                c.level_score, c.max_score, c.is_deduction, c.description, c.display_order,
                m.name AS module_name,
                sm.name AS sub_module_name
            FROM score_categories AS c
            JOIN evaluation_modules AS m ON m.id = c.module_id
            LEFT JOIN evaluation_sub_modules AS sm ON sm.id = c.sub_module_id
            ORDER BY m.display_order, sm.display_order, c.display_order, c.id
            """
        )
        rows = cur.fetchall()
    return [CategoryOut(**dict(r)) for r in rows]


# ----------------------------------------------------------------------------
# 模块树（含子模块），方便前端做联动
# ----------------------------------------------------------------------------
@router.get("/category-tree")
def get_category_tree(conn: PsycopgConnection = Depends(get_db), _: User = Depends(require_student)):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT id, code, name, weight, base_score, max_score, description, display_order
            FROM evaluation_modules
            ORDER BY display_order, id
            """
        )
        modules = [dict(r) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT id, module_id, code, name, max_score, description, display_order
            FROM evaluation_sub_modules
            ORDER BY display_order, id
            """
        )
        sub_modules = [dict(r) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT
                id, module_id, sub_module_id, name,
                level::text AS level, level_score, max_score, is_deduction,
                description, display_order
            FROM score_categories
            ORDER BY display_order, id
            """
        )
        categories = [dict(r) for r in cur.fetchall()]

    # 拼装树形结构
    sub_map: dict[int, list[dict]] = {}
    for sm in sub_modules:
        sm["categories"] = []
        sub_map.setdefault(sm["module_id"], []).append(sm)

    sm_id_map = {sm["id"]: sm for sm in sub_modules}
    for c in categories:
        if c["sub_module_id"] and c["sub_module_id"] in sm_id_map:
            sm_id_map[c["sub_module_id"]]["categories"].append(c)

    for m in modules:
        m["sub_modules"] = sub_map.get(m["id"], [])
    return modules


# ----------------------------------------------------------------------------
# 提交申报
# ----------------------------------------------------------------------------
@router.post("/submissions", response_model=SubmissionOut)
def create_submission(
    payload: SubmissionCreate,
    conn: PsycopgConnection = Depends(get_db),
    current_user: User = Depends(require_student),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT id FROM evaluation_terms WHERE id = %s", (payload.term_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="学期不存在")

        cur.execute(
            "SELECT id, max_score, is_deduction FROM score_categories WHERE id = %s",
            (payload.category_id,),
        )
        cat = cur.fetchone()
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="加分项不存在")

        if payload.requested_score > float(cat["max_score"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"申请分值超过上限（{cat['max_score']}）",
            )

        # 等级合法性
        valid_levels = {"national", "provincial", "school", "department", "none"}
        if payload.level not in valid_levels:
            raise HTTPException(status_code=400, detail="等级取值不合法")

        cur.execute(
            """
            INSERT INTO score_submissions
                (student_id, term_id, category_id, level, title, description,
                 requested_score, proof_url, is_deduction)
            VALUES (%s, %s, %s, %s::awardlevel, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                current_user.id,
                payload.term_id,
                payload.category_id,
                payload.level,
                payload.title,
                payload.description,
                payload.requested_score,
                payload.proof_url,
                bool(cat["is_deduction"]) or payload.is_deduction,
            ),
        )
        new_id = cur.fetchone()["id"]
        cur.execute(_SUBMISSION_DETAIL_SQL, (new_id,))
        row = cur.fetchone()
    conn.commit()
    return _row_to_submission_out(dict(row))


@router.post("/upload-proof")
async def upload_proof(
    file: UploadFile = File(...),
    _: User = Depends(require_student),
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG/WEBP/GIF 图片")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="图片大小不能超过 5MB")

    ext_map = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    filename = f"{uuid4().hex}{ext_map[file.content_type]}"
    target = UPLOAD_DIR / filename
    target.write_bytes(content)

    return {
        "filename": filename,
        "url": f"http://127.0.0.1:8000/uploads/proofs/{filename}",
    }


# ----------------------------------------------------------------------------
# 我的申报历史
# ----------------------------------------------------------------------------
@router.get("/submissions", response_model=list[SubmissionOut])
def list_my_submissions(
    conn: PsycopgConnection = Depends(get_db),
    current_user: User = Depends(require_student),
):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(_SUBMISSION_LIST_SQL + " WHERE s.student_id = %s ORDER BY s.created_at DESC",
                    (current_user.id,))
        rows = cur.fetchall()
    return [_row_to_submission_out(dict(r)) for r in rows]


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
        sm.name AS sub_module_name
    FROM score_submissions s
    JOIN evaluation_terms t ON t.id = s.term_id
    JOIN score_categories c ON c.id = s.category_id
    JOIN evaluation_modules m ON m.id = c.module_id
    LEFT JOIN evaluation_sub_modules sm ON sm.id = c.sub_module_id
"""

_SUBMISSION_DETAIL_SQL = _SUBMISSION_LIST_SQL + " WHERE s.id = %s"


def _row_to_submission_out(row: dict) -> SubmissionOut:
    return SubmissionOut(
        id=row["id"],
        term_id=row["term_id"],
        term_name=row.get("term_name") or "",
        category_id=row["category_id"],
        category_name=row.get("category_name") or "",
        module_name=row.get("module_name"),
        sub_module_name=row.get("sub_module_name"),
        level=str(row.get("level") or "none"),
        title=row["title"],
        description=row.get("description"),
        requested_score=float(row["requested_score"]),
        proof_url=row.get("proof_url"),
        status=str(row["status"]),
        is_deduction=bool(row.get("is_deduction", False)),
        created_at=row["created_at"],
    )
