"""
数据模型层 - dataclass 定义
"""
import enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


class UserRole(str, enum.Enum):
    student = "student"
    admin = "admin"


class SubmissionStatus(str, enum.Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class ReviewAction(str, enum.Enum):
    approved = "approved"
    rejected = "rejected"


class AwardLevel(str, enum.Enum):
    national = "national"
    provincial = "provincial"
    school = "school"
    department = "department"
    none = "none"


def _role(value: Any) -> UserRole:
    if isinstance(value, UserRole):
        return value
    return UserRole(str(value))


def _submission_status(value: Any) -> SubmissionStatus:
    if isinstance(value, SubmissionStatus):
        return value
    return SubmissionStatus(str(value))


def _review_action(value: Any) -> ReviewAction:
    if isinstance(value, ReviewAction):
        return value
    return ReviewAction(str(value))


def _award_level(value: Any) -> AwardLevel:
    if isinstance(value, AwardLevel):
        return value
    if value is None:
        return AwardLevel.none
    return AwardLevel(str(value))


@dataclass
class User:
    id: int
    username: str
    password_hash: str
    full_name: str
    student_id: str | None
    class_name: str | None
    major: str | None
    role: UserRole
    created_at: datetime

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "User":
        return cls(
            id=row["id"],
            username=row["username"],
            password_hash=row["password_hash"],
            full_name=row["full_name"],
            student_id=row.get("student_id"),
            class_name=row.get("class_name"),
            major=row.get("major"),
            role=_role(row["role"]),
            created_at=row["created_at"],
        )


@dataclass
class EvaluationTerm:
    id: int
    academic_year: str
    term_number: int
    display_name: str


@dataclass
class EvaluationModule:
    id: int
    code: str
    name: str
    weight: float
    base_score: float
    max_score: float
    description: str | None = None
    display_order: int = 0


@dataclass
class EvaluationSubModule:
    id: int
    module_id: int
    code: str
    name: str
    max_score: float | None = None
    description: str | None = None
    display_order: int = 0


@dataclass
class ScoreCategory:
    id: int
    module_id: int
    sub_module_id: int | None
    name: str
    level: AwardLevel
    level_score: float
    max_score: float
    is_deduction: bool
    description: str | None = None
    display_order: int = 0


@dataclass
class ScoreSubmission:
    id: int
    student_id: int
    term_id: int
    category_id: int
    level: AwardLevel
    title: str
    description: str | None
    requested_score: float
    proof_url: str | None
    status: SubmissionStatus
    is_deduction: bool
    created_at: datetime
    updated_at: datetime | None = None
    term_name: str | None = None
    category_name: str | None = None
    module_name: str | None = None
    sub_module_name: str | None = None

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "ScoreSubmission":
        return cls(
            id=row["id"],
            student_id=row["student_id"],
            term_id=row["term_id"],
            category_id=row["category_id"],
            level=_award_level(row.get("level")),
            title=row["title"],
            description=row.get("description"),
            requested_score=float(row["requested_score"]),
            proof_url=row.get("proof_url"),
            status=_submission_status(row["status"]),
            is_deduction=bool(row.get("is_deduction", False)),
            created_at=row["created_at"],
            updated_at=row.get("updated_at"),
            term_name=row.get("term_name"),
            category_name=row.get("category_name"),
            module_name=row.get("module_name"),
            sub_module_name=row.get("sub_module_name"),
        )


@dataclass
class SubmissionReview:
    id: int
    submission_id: int
    reviewer_id: int
    action: ReviewAction
    comment: str | None
    reviewed_at: datetime

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "SubmissionReview":
        return cls(
            id=row["id"],
            submission_id=row["submission_id"],
            reviewer_id=row["reviewer_id"],
            action=_review_action(row["action"]),
            comment=row.get("comment"),
            reviewed_at=row["reviewed_at"],
        )


@dataclass
class StudentGpaRecord:
    id: int
    student_id: int
    term_id: int
    gpa: float
    total_credits: float | None = None
    remarks: str | None = None
    updated_at: datetime | None = None
