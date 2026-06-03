"""
Pydantic Schemas - 综测平台数据传输对象
"""
from datetime import datetime

from pydantic import BaseModel, Field


# ============================================================================
# 模块 / 子模块
# ============================================================================
class ModuleOut(BaseModel):
    id: int
    code: str
    name: str
    weight: float
    base_score: float
    max_score: float
    description: str | None = None
    display_order: int = 0


class SubModuleOut(BaseModel):
    id: int
    module_id: int
    code: str
    name: str
    max_score: float | None = None
    description: str | None = None
    display_order: int = 0


# ============================================================================
# 加分项字典
# ============================================================================
class CategoryOut(BaseModel):
    id: int
    module_id: int
    sub_module_id: int | None = None
    module_name: str | None = None
    sub_module_name: str | None = None
    name: str
    level: str = "none"
    level_score: float = 0.0
    max_score: float
    is_deduction: bool = False
    description: str | None = None
    display_order: int = 0


class CategoryUpdate(BaseModel):
    name: str | None = None
    level_score: float | None = None
    max_score: float | None = None
    description: str | None = None
    is_deduction: bool | None = None


class CategoryTreeNode(BaseModel):
    """以模块/子模块为分组的树形结构"""
    module_id: int
    module_code: str
    module_name: str
    weight: float
    base_score: float
    max_score: float
    sub_modules: list[dict] = []


# ============================================================================
# 学期
# ============================================================================
class TermOut(BaseModel):
    id: int
    display_name: str


# ============================================================================
# 申报
# ============================================================================
class SubmissionCreate(BaseModel):
    term_id: int
    category_id: int
    level: str = "none"
    title: str = Field(min_length=2, max_length=200)
    description: str | None = None
    requested_score: float
    proof_url: str | None = None
    is_deduction: bool = False


class SubmissionOut(BaseModel):
    id: int
    term_id: int
    term_name: str
    category_id: int
    category_name: str
    module_name: str | None = None
    sub_module_name: str | None = None
    level: str = "none"
    title: str
    description: str | None
    requested_score: float
    proof_url: str | None = None
    status: str
    is_deduction: bool = False
    created_at: datetime


# ============================================================================
# 审核
# ============================================================================
class ReviewCreate(BaseModel):
    action: str
    comment: str | None = None


class ReviewOut(BaseModel):
    id: int
    submission_id: int
    reviewer_name: str
    action: str
    comment: str | None
    reviewed_at: datetime


# ============================================================================
# 学分绩
# ============================================================================
class GpaUpdate(BaseModel):
    student_id: int
    term_id: int
    gpa: float = Field(ge=0, le=100)
    total_credits: float | None = None
    remarks: str | None = None


# ============================================================================
# 统计 / 排行榜
# ============================================================================
class ModuleScore(BaseModel):
    """单个模块的得分明细"""
    module_code: str
    module_name: str
    weight: float
    base_score: float
    raw_add: float
    raw_minus: float
    final_score: float
    max_score: float
    items: list[dict] = []


class StudentScoreBreakdown(BaseModel):
    """学生综测分明细（含四模块分解）"""
    student_id: int
    term_id: int
    modules: list[ModuleScore]
    weighted_total: float


class LeaderboardRow(BaseModel):
    """排行榜行（按专业分组，major_rank 为专业内名次）"""
    student_id: int
    student_no: str | None
    student_name: str
    class_name: str | None
    major: str | None = None
    major_rank: int
    moral_score: float
    academic_score: float
    physical_score: float
    ability_score: float
    total_score: float
