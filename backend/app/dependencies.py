"""
FastAPI 依赖注入
"""
from typing import Optional
from fastapi import Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import User, Post, Comment, Like
from app.auth import get_current_user, get_current_user_optional
import math


# ==================== 分页依赖 ====================

class PaginationParams:
    """分页参数"""
    def __init__(
        self,
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(20, ge=1, le=50, description="每页数量")
    ):
        self.page = page
        self.page_size = page_size
        self.offset = (page - 1) * page_size

    def get_total_pages(self, total: int) -> int:
        """计算总页数"""
        return math.ceil(total / self.page_size)


# ==================== 用户依赖 ====================

async def get_required_user(user: User = Depends(get_current_user)) -> User:
    """获取必需的当前用户"""
    return user


async def get_optional_user(user: Optional[User] = Depends(get_current_user_optional)) -> Optional[User]:
    """获取可选的当前用户"""
    return user


# ==================== 资源依赖 ====================

async def get_post_by_id(
    post_id: str,
    db: AsyncSession = Depends(get_db)
) -> Post:
    """根据ID获取帖子"""
    result = await db.execute(
        select(Post).where(Post.id == post_id, Post.status == "active")
    )
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在"
        )
    return post


async def get_comment_by_id(
    comment_id: str,
    db: AsyncSession = Depends(get_db)
) -> Comment:
    """根据ID获取评论"""
    result = await db.execute(
        select(Comment).where(Comment.id == comment_id, Comment.status == "active")
    )
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在"
        )
    return comment


# ==================== 业务依赖 ====================

async def check_post_ownership(
    post: Post = Depends(get_post_by_id),
    user: User = Depends(get_required_user)
) -> Post:
    """检查帖子所有权"""
    if post.author_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权操作此帖子"
        )
    return post


async def check_comment_ownership(
    comment: Comment = Depends(get_comment_by_id),
    user: User = Depends(get_required_user)
) -> Comment:
    """检查评论所有权"""
    if comment.author_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权操作此评论"
        )
    return comment
