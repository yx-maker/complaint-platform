"""
话题路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import Topic, Post, Like, User
from app.schemas import (
    TopicResponse, TopicListResponse, PostResponse,
    PostListResponse, PostAuthorResponse, ResponseSchema
)
from app.auth import get_current_user_optional
from app.dependencies import PaginationParams
import math

router = APIRouter(prefix="/topics", tags=["话题"])


@router.get("", response_model=ResponseSchema)
async def get_hot_topics(
    limit: int = Query(default=20, ge=1, le=50, description="返回数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取热门话题榜"""
    # 查询话题，按 post_count 降序排列
    query = select(Topic).where(Topic.post_count > 0).order_by(
        Topic.post_count.desc()
    ).limit(limit)

    result = await db.execute(query)
    topics = result.scalars().all()

    # 计算每个话题的总点赞数
    items = []
    for topic in topics:
        # 查询该话题下所有帖子的点赞总和
        likes_query = select(func.coalesce(func.sum(Post.like_count), 0)).where(
            Post.topic_id == topic.id,
            Post.status == "active",
        )
        total_likes = await db.scalar(likes_query) or 0

        items.append(TopicResponse(
            id=topic.id,
            name=topic.name,
            summary=topic.summary,
            post_count=topic.post_count,
            total_likes=total_likes,
            created_at=topic.created_at,
        ).model_dump())

    return ResponseSchema(
        data=TopicListResponse(items=items, total=len(items)).model_dump()
    )


@router.get("/{topic_id}", response_model=ResponseSchema)
async def get_topic(
    topic_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取话题详情"""
    result = await db.execute(select(Topic).where(Topic.id == topic_id))
    topic = result.scalar_one_or_none()

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="话题不存在"
        )

    # 计算总点赞数
    likes_query = select(func.coalesce(func.sum(Post.like_count), 0)).where(
        Post.topic_id == topic.id,
        Post.status == "active",
    )
    total_likes = await db.scalar(likes_query) or 0

    return ResponseSchema(
        data=TopicResponse(
            id=topic.id,
            name=topic.name,
            summary=topic.summary,
            post_count=topic.post_count,
            total_likes=total_likes,
            created_at=topic.created_at,
        ).model_dump()
    )


@router.get("/{topic_id}/posts", response_model=ResponseSchema)
async def get_topic_posts(
    topic_id: str,
    sort: str = Query("latest", description="排序: latest/hottest"),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """获取话题下的帖子列表"""
    # 检查话题是否存在
    result = await db.execute(select(Topic).where(Topic.id == topic_id))
    topic = result.scalar_one_or_none()

    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="话题不存在"
        )

    # 构建查询
    query = select(Post).where(
        Post.topic_id == topic_id,
        Post.status == "active",
    )

    # 获取总数
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # 排序
    if sort == "hottest":
        query = query.order_by(Post.like_count.desc(), Post.created_at.desc())
    else:
        query = query.order_by(Post.created_at.desc())

    # 分页
    query = query.offset(pagination.offset).limit(pagination.page_size)

    # 执行查询
    result = await db.execute(query)
    posts = result.scalars().all()

    # 格式化响应
    items = []
    for post in posts:
        author = None
        if not post.is_anonymous and post.author:
            author = PostAuthorResponse.model_validate(post.author).model_dump()

        items.append({
            "id": post.id,
            "author": author,
            "topic_id": post.topic_id,
            "topic_name": topic.name if post.topic_id else None,
            "is_anonymous": post.is_anonymous,
            "category": post.category,
            "city": post.city,
            "emotion_tag": post.emotion_tag,
            "complaint_content": post.complaint_content,
            "suggestion_content": post.suggestion_content,
            "ai_suggestion": post.ai_suggestion,
            "like_count": post.like_count,
            "comment_count": post.comment_count,
            "is_liked": False,
            "created_at": post.created_at,
            "updated_at": post.updated_at,
        })

    return ResponseSchema(
        data=PostListResponse(
            items=items,
            total=total or 0,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=math.ceil((total or 0) / pagination.page_size),
        ).model_dump()
    )
