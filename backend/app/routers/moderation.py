"""
内容审核路由
"""
import json
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel, Field
from app.database import get_db
from app.models import User, ModerationLog
from app.schemas import ResponseSchema, ModerationResult, ModerationLogResponse
from app.auth import get_current_user
from app.dependencies import PaginationParams
from app.services import ContentModerationService, create_content_moderation_service

router = APIRouter(prefix="/moderation", tags=["内容审核"])


# ==================== 请求模型 ====================

class CheckContentRequest(BaseModel):
    """审核内容请求"""
    content: str = Field(min_length=1, max_length=2000, description="待审核内容")
    content_type: str = Field(default="complaint", description="内容类型: complaint / suggestion")


# ==================== 依赖注入 ====================

def get_moderation_service() -> ContentModerationService:
    """获取审核服务实例"""
    return create_content_moderation_service()


# ==================== 路由 ====================

@router.post("/check", response_model=ResponseSchema)
async def check_content(
    request: CheckContentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    moderation_service: ContentModerationService = Depends(get_moderation_service),
):
    """
    手动触发内容审核

    用于前端预检查或管理用途。
    """
    try:
        result = await moderation_service.moderate(
            content=request.content,
            content_type=request.content_type,
        )

        # 记录审核日志
        log_entry = ModerationLog(
            user_id=current_user.id,
            content_type=request.content_type,
            content=request.content,
            risk_level=result.risk_level,
            score=result.score,
            reasons=json.dumps(result.reasons, ensure_ascii=False),
            suggestion=result.suggestion,
            raw_response=result.raw_response,
        )
        db.add(log_entry)
        await db.flush()

        return ResponseSchema(
            data=ModerationResult(
                risk_level=result.risk_level,
                score=result.score,
                reasons=result.reasons,
                suggestion=result.suggestion,
            ).model_dump()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"审核服务暂时不可用: {str(e)}"
        )


@router.get("/logs", response_model=ResponseSchema)
async def get_moderation_logs(
    risk_level: Optional[str] = Query(None, description="风险等级筛选: low / medium / high"),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取审核日志（当前用户的）"""
    query = select(ModerationLog).where(ModerationLog.user_id == current_user.id)

    if risk_level:
        query = query.where(ModerationLog.risk_level == risk_level)

    # 获取总数
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # 分页排序
    query = query.order_by(ModerationLog.created_at.desc())
    query = query.offset(pagination.offset).limit(pagination.page_size)

    result = await db.execute(query)
    logs = result.scalars().all()

    # 格式化响应
    items = []
    for log in logs:
        reasons = []
        if log.reasons:
            try:
                reasons = json.loads(log.reasons)
            except json.JSONDecodeError:
                reasons = [log.reasons]

        items.append(ModerationLogResponse(
            id=log.id,
            post_id=log.post_id,
            user_id=log.user_id,
            content_type=log.content_type,
            content=log.content,
            risk_level=log.risk_level,
            score=log.score,
            reasons=reasons,
            suggestion=log.suggestion or "",
            created_at=log.created_at,
        ).model_dump())

    from app.schemas import PostListResponse
    return ResponseSchema(
        data={
            "items": items,
            "total": total or 0,
            "page": pagination.page,
            "page_size": pagination.page_size,
        }
    )


@router.get("/health")
async def moderation_health_check():
    """审核服务健康检查"""
    api_key = (
        os.getenv("LLM_API_KEY", "")
        or os.getenv("ANTHROPIC_AUTH_TOKEN", "")
        or os.getenv("XIAOMI_API_KEY", "")
    )
    api_base = (
        os.getenv("LLM_API_BASE", "")
        or os.getenv("ANTHROPIC_BASE_URL", "https://api.openai.com/v1")
    )
    model = (
        os.getenv("LLM_MODEL", "")
        or os.getenv("ANTHROPIC_MODEL", "gpt-3.5-turbo")
    )

    return {
        "status": "healthy",
        "service": "content_moderation",
        "config": {
            "api_base": api_base,
            "model": model,
            "has_api_key": bool(api_key),
        }
    }


import os
