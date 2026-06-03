"""管理员：自然语言生成只读 SQL 并执行（需配置 LLM）。"""
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAIError

from app.api.deps import require_admin
from app.core.config import settings
from app.models import User
from app.services import nl_sql as nl_sql_service
from pydantic import BaseModel, Field


router = APIRouter(prefix="/admin", tags=["admin-nl-sql"])


class NlQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    dry_run: bool = False


class NlQueryResponse(BaseModel):
    generated_sql: str
    validated_sql: str
    executed_sql: str
    columns: list[str] | None = None
    rows: list[dict[str, Any]] | None = None
    row_count: int | None = None
    answer: str | None = None


@router.post("/nl-query", response_model=NlQueryResponse)
def admin_nl_query(
    body: NlQueryRequest,
    _: User = Depends(require_admin),
) -> NlQueryResponse:
    """
    使用 OpenAI 兼容 Chat Completions 将自然语言转为只读 SELECT，校验后执行。
    需配置环境变量 LLM_API_KEY；未配置时返回 503。
    """
    if not settings.llm_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="NL→SQL 未启用：请配置 LLM_API_KEY",
        )

    try:
        data = nl_sql_service.run_nl_query_pipeline(body.question, body.dry_run)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    except (APIConnectionError, APITimeoutError, APIStatusError, OpenAIError) as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OpenAI 请求失败: {e!s}",
        ) from e
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"执行失败: {e!s}",
        ) from e

    return NlQueryResponse(**data)
