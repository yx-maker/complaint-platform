"""
评论路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import Comment, Post, User
from app.schemas import (
    CommentCreate, CommentUpdate, CommentResponse,
    CommentAuthorResponse, CommentListResponse, ResponseSchema
)
from app.auth import get_current_user
from app.dependencies import (
    PaginationParams, get_post_by_id, get_comment_by_id,
    check_comment_ownership
)
import math

router = APIRouter(tags=["评论"])


def format_comment_response(comment: Comment) -> dict:
    """格式化评论响应"""
    author = None
    if not comment.is_anonymous and comment.author:
        author = CommentAuthorResponse.model_validate(comment.author).model_dump()

    return {
        "id": comment.id,
        "post_id": comment.post_id,
        "author": author,
        "is_anonymous": comment.is_anonymous,
        "content": comment.content,
        "parent_id": comment.parent_id,
        "created_at": comment.created_at,
        "updated_at": comment.updated_at
    }


@router.get("/posts/{post_id}/comments", response_model=ResponseSchema)
async def get_comments(
    post_id: str,
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """获取帖子的评论列表"""
    # 检查帖子是否存在
    result = await db.execute(
        select(Post).where(Post.id == post_id, Post.status == "active")
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在"
        )

    # 获取总数
    count_query = select(func.count()).where(
        Comment.post_id == post_id,
        Comment.status == "active"
    )
    total = await db.scalar(count_query)

    # 获取评论
    query = (
        select(Comment)
        .where(Comment.post_id == post_id, Comment.status == "active")
        .order_by(Comment.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    result = await db.execute(query)
    comments = result.scalars().all()

    # 格式化响应
    items = [format_comment_response(comment) for comment in comments]

    return ResponseSchema(
        data=CommentListResponse(
            items=items,
            total=total or 0,
            page=pagination.page,
            page_size=pagination.page_size
        ).model_dump()
    )


@router.post("/posts/{post_id}/comments", response_model=ResponseSchema, status_code=201)
async def create_comment(
    post_id: str,
    data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建评论"""
    # 检查帖子是否存在
    result = await db.execute(
        select(Post).where(Post.id == post_id, Post.status == "active")
    )
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在"
        )

    # 如果是回复，检查父评论是否存在
    if data.parent_id:
        result = await db.execute(
            select(Comment).where(
                Comment.id == data.parent_id,
                Comment.post_id == post_id,
                Comment.status == "active"
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="父评论不存在"
            )

    # 创建评论
    comment = Comment(
        post_id=post_id,
        author_id=current_user.id,
        content=data.content,
        parent_id=data.parent_id,
        is_anonymous=data.is_anonymous
    )
    db.add(comment)

    # 更新帖子评论计数
    post.comment_count += 1

    await db.flush()
    await db.refresh(comment)

    return ResponseSchema(
        data=format_comment_response(comment)
    )


@router.put("/comments/{comment_id}", response_model=ResponseSchema)
async def update_comment(
    comment_id: str,
    data: CommentUpdate,
    comment: Comment = Depends(check_comment_ownership),
    db: AsyncSession = Depends(get_db)
):
    """更新评论"""
    comment.content = data.content
    await db.flush()
    await db.refresh(comment)

    return ResponseSchema(
        data=format_comment_response(comment)
    )


@router.delete("/comments/{comment_id}", response_model=ResponseSchema)
async def delete_comment(
    comment_id: str,
    comment: Comment = Depends(check_comment_ownership),
    db: AsyncSession = Depends(get_db)
):
    """删除评论（软删除）"""
    comment.status = "deleted"

    # 更新帖子评论计数
    result = await db.execute(select(Post).where(Post.id == comment.post_id))
    post = result.scalar_one_or_none()
    if post and post.comment_count > 0:
        post.comment_count -= 1

    await db.flush()

    return ResponseSchema(message="评论已删除")
