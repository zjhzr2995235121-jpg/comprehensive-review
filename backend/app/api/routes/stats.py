"""统计与排行榜 API（基于四模块加权计算）"""
from fastapi import APIRouter, Depends
from psycopg2.extensions import connection as PsycopgConnection

from app.api.deps import require_admin, require_student
from app.db.session import get_db
from app.models import User
from app.schemas.score import LeaderboardRow
from app.services.score_calculator import (
    compute_term_leaderboard,
    compute_total_score,
)

router = APIRouter(prefix="/stats", tags=["stats"])


# ----------------------------------------------------------------------------
# 学期排行榜（管理员）—— 按专业分组、专业内按加权总分排名，含四模块分项
# ----------------------------------------------------------------------------
@router.get("/term/{term_id}/leaderboard", response_model=list[LeaderboardRow])
def get_term_leaderboard(
    term_id: int,
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    return compute_term_leaderboard(conn, term_id)


# ----------------------------------------------------------------------------
# 学生本人 - 学期总分（含四模块分解）
# ----------------------------------------------------------------------------
@router.get("/my/{term_id}")
def get_my_term_score(
    term_id: int,
    conn: PsycopgConnection = Depends(get_db),
    current_user: User = Depends(require_student),
):
    result = compute_total_score(conn, current_user.id, term_id)
    return {
        "term_id": term_id,
        "total_score": result["weighted_total"],
        "modules": result["modules"],
    }


# ----------------------------------------------------------------------------
# 学生本人 - 模块分解明细
# ----------------------------------------------------------------------------
@router.get("/my/{term_id}/breakdown")
def get_my_breakdown(
    term_id: int,
    conn: PsycopgConnection = Depends(get_db),
    current_user: User = Depends(require_student),
):
    return compute_total_score(conn, current_user.id, term_id)


# ----------------------------------------------------------------------------
# 管理员查看任意学生的分解明细
# ----------------------------------------------------------------------------
@router.get("/admin/{student_id}/{term_id}/breakdown")
def get_student_breakdown(
    student_id: int,
    term_id: int,
    conn: PsycopgConnection = Depends(get_db),
    _: User = Depends(require_admin),
):
    return compute_total_score(conn, student_id, term_id)
