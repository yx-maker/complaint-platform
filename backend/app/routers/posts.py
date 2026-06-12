"""
帖子路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from app.database import get_db, AsyncSessionLocal
import json as json_module
from app.models import Post, User, Like, Topic, ModerationLog
from app.schemas import (
    PostCreate, PostUpdate, PostResponse, PostListResponse,
    PostAuthorResponse, ResponseSchema, CATEGORIES, EMOTION_TAGS
)
from app.auth import get_current_user, get_current_user_optional
from app.dependencies import PaginationParams, get_post_by_id, check_post_ownership
from app.services.topic_service import TopicService, FastTopicService
from app.services.embedding_service import EmbeddingService
from app.services.content_moderation import ContentModerationService, create_content_moderation_service
import math
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/posts", tags=["帖子"])


async def _assign_topic_background(post_id: str, complaint: str, category: str, city: str):
    """后台任务：AI 话题匹配与分配"""
    try:
        async with AsyncSessionLocal() as db:
            # 获取帖子当前状态
            result = await db.execute(select(Post).where(Post.id == post_id))
            post = result.scalar_one_or_none()
            if not post:
                return

            old_topic_id = post.topic_id

            topic_service = TopicService()

            # AI 匹配或创建话题
            match_result = await topic_service.match_or_create_topic(
                db=db,
                complaint=complaint,
                category=category,
                city=city,
            )

            # 如果 AI 匹配到不同的话题，需要更新
            if match_result.topic_id != old_topic_id:
                # 减少旧话题的计数
                if old_topic_id:
                    old_topic_result = await db.execute(
                        select(Topic).where(Topic.id == old_topic_id)
                    )
                    old_topic = old_topic_result.scalar_one_or_none()
                    if old_topic and old_topic.post_count > 0:
                        old_topic.post_count -= 1

                # 更新帖子的 topic_id
                post.topic_id = match_result.topic_id

                # 增加新话题的计数
                new_topic_result = await db.execute(
                    select(Topic).where(Topic.id == match_result.topic_id)
                )
                new_topic = new_topic_result.scalar_one_or_none()
                if new_topic:
                    new_topic.post_count += 1

                await db.commit()
                logger.info(f"Post {post_id} reassigned to topic {match_result.topic_name} (new={match_result.is_new})")
            else:
                logger.info(f"Post {post_id} already assigned to correct topic")
    except Exception as e:
        logger.error(f"Failed to assign topic for post {post_id}: {e}")


async def _index_embedding_background(
    post_id: str, complaint_content: str, suggestion_content: str
):
    """后台任务：为帖子生成并存储 embedding 向量"""
    try:
        async with AsyncSessionLocal() as db:
            embedding_service = EmbeddingService()
            await embedding_service.index_post(
                db=db,
                post_id=post_id,
                complaint_content=complaint_content,
                suggestion_content=suggestion_content,
            )
            await db.commit()
            logger.info(f"Indexed embedding for post {post_id}")
    except Exception as e:
        logger.error(f"Failed to index embedding for post {post_id}: {e}")


def format_post_response(post: Post, current_user: Optional[User] = None) -> dict:
    """格式化帖子响应"""
    author = None
    if not post.is_anonymous and post.author:
        author = PostAuthorResponse.model_validate(post.author).model_dump()

    # 话题信息
    topic_id = post.topic_id if hasattr(post, 'topic_id') else None
    topic_name = None
    if hasattr(post, 'topic') and post.topic:
        topic_name = post.topic.name

    return {
        "id": post.id,
        "author": author,
        "topic_id": topic_id,
        "topic_name": topic_name,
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
        "updated_at": post.updated_at
    }


@router.get("", response_model=ResponseSchema)
async def get_posts(
    category: Optional[str] = Query(None, description="分类筛选"),
    city: Optional[str] = Query(None, description="城市筛选"),
    emotion: Optional[str] = Query(None, description="情绪筛选"),
    keyword: Optional[str] = Query(None, max_length=100, description="关键词搜索"),
    sort: str = Query("latest", description="排序: latest/hottest"),
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """获取帖子列表"""
    # 构建查询
    query = select(Post).where(Post.status == "active")

    # 筛选条件
    if category:
        query = query.where(Post.category == category)
    if city:
        query = query.where(Post.city == city)
    if emotion:
        query = query.where(Post.emotion_tag == emotion)
    if keyword:
        query = query.where(
            or_(
                Post.complaint_content.ilike(f"%{keyword}%"),
                Post.suggestion_content.ilike(f"%{keyword}%")
            )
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
    items = [format_post_response(post, current_user) for post in posts]

    return ResponseSchema(
        data=PostListResponse(
            items=items,
            total=total or 0,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=math.ceil((total or 0) / pagination.page_size)
        ).model_dump()
    )


@router.post("", response_model=ResponseSchema, status_code=201)
async def create_post(
    data: PostCreate,
    background_tasks: BackgroundTasks,
    force: bool = Query(False, description="强制发布（跳过 medium 风险拦截）"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建帖子（含 AI 内容审核）"""
    # 验证分类
    if data.category not in CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"分类必须是: {', '.join(CATEGORIES)}"
        )

    # 验证情绪标签
    if data.emotion_tag not in EMOTION_TAGS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"情绪标签必须是: {', '.join(EMOTION_TAGS)}"
        )

    # ==================== AI 内容审核 ====================
    moderation_service = create_content_moderation_service()

    # 并行审核抱怨和建议内容
    import asyncio
    complaint_result, suggestion_result = await asyncio.gather(
        moderation_service.moderate(
            content=data.complaint_content,
            content_type="complaint",
        ),
        moderation_service.moderate(
            content=data.suggestion_content,
            content_type="suggestion",
        ),
    )

    # 取较高的风险等级
    level_order = {"low": 0, "medium": 1, "high": 2}
    max_level = max(
        complaint_result.risk_level,
        suggestion_result.risk_level,
        key=lambda x: level_order.get(x, 1),
    )
    max_score = max(complaint_result.score, suggestion_result.score)

    # 合并原因
    all_reasons = []
    if complaint_result.reasons:
        all_reasons.extend([f"[抱怨] {r}" for r in complaint_result.reasons])
    if suggestion_result.reasons:
        all_reasons.extend([f"[建议] {r}" for r in suggestion_result.reasons])

    # 合并修改建议
    suggestions = []
    if complaint_result.suggestion:
        suggestions.append(f"[抱怨] {complaint_result.suggestion}")
    if suggestion_result.suggestion:
        suggestions.append(f"[建议] {suggestion_result.suggestion}")
    combined_suggestion = "；".join(suggestions) if suggestions else ""

    # 记录审核日志（抱怨）
    complaint_log = ModerationLog(
        user_id=current_user.id,
        content_type="complaint",
        content=data.complaint_content,
        risk_level=complaint_result.risk_level,
        score=complaint_result.score,
        reasons=json_module.dumps(complaint_result.reasons, ensure_ascii=False),
        suggestion=complaint_result.suggestion,
        raw_response=complaint_result.raw_response,
    )
    db.add(complaint_log)

    # 记录审核日志（建议）
    suggestion_log = ModerationLog(
        user_id=current_user.id,
        content_type="suggestion",
        content=data.suggestion_content,
        risk_level=suggestion_result.risk_level,
        score=suggestion_result.score,
        reasons=json_module.dumps(suggestion_result.reasons, ensure_ascii=False),
        suggestion=suggestion_result.suggestion,
        raw_response=suggestion_result.raw_response,
    )
    db.add(suggestion_log)

    # 高风险 → 禁止发布
    if max_level == "high":
        await db.flush()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": 2,
                "message": "内容存在严重违规，禁止发布",
                "data": {
                    "moderation": {
                        "risk_level": max_level,
                        "score": max_score,
                        "reasons": all_reasons,
                        "suggestion": combined_suggestion,
                    }
                }
            }
        )

    # 中风险且未强制 → 返回警告
    if max_level == "medium" and not force:
        await db.flush()
        return ResponseSchema(
            code=1,
            message="内容存在风险，请确认是否继续发布",
            data={
                "moderation": {
                    "risk_level": max_level,
                    "score": max_score,
                    "reasons": all_reasons,
                    "suggestion": combined_suggestion,
                },
                "post": None,
            }
        )

    # ==================== 创建帖子 ====================
    post = Post(
        author_id=current_user.id,
        is_anonymous=data.is_anonymous,
        category=data.category,
        city=data.city,
        emotion_tag=data.emotion_tag,
        complaint_content=data.complaint_content,
        suggestion_content=data.suggestion_content
    )
    db.add(post)
    await db.flush()
    await db.refresh(post)

    # 更新审核日志的 post_id
    complaint_log.post_id = post.id
    suggestion_log.post_id = post.id

    # 快速关键词匹配（同步，不阻塞响应）
    try:
        fast_service = FastTopicService()
        matched_topic = await fast_service.match_topic_fast(db, data.complaint_content, data.category)
        if matched_topic:
            post.topic_id = matched_topic.id
            matched_topic.post_count += 1
            await db.flush()
    except Exception as e:
        logger.warning(f"Fast topic matching failed: {e}")

    # 后台 AI 话题匹配（更精准，不阻塞响应）
    background_tasks.add_task(
        _assign_topic_background,
        post.id,
        data.complaint_content,
        data.category,
        data.city,
    )

    # 后台生成 embedding 向量（用于 RAG 检索）
    background_tasks.add_task(
        _index_embedding_background,
        post.id,
        data.complaint_content,
        data.suggestion_content,
    )

    return ResponseSchema(
        data=format_post_response(post, current_user)
    )


@router.get("/{post_id}", response_model=ResponseSchema)
async def get_post(
    post: Post = Depends(get_post_by_id),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """获取帖子详情"""
    return ResponseSchema(
        data=format_post_response(post, current_user)
    )


@router.put("/{post_id}", response_model=ResponseSchema)
async def update_post(
    data: PostUpdate,
    post: Post = Depends(check_post_ownership),
    db: AsyncSession = Depends(get_db)
):
    """更新帖子"""
    update_data = data.model_dump(exclude_unset=True)

    # 验证分类
    if "category" in update_data and update_data["category"] not in CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"分类必须是: {', '.join(CATEGORIES)}"
        )

    # 验证情绪标签
    if "emotion_tag" in update_data and update_data["emotion_tag"] not in EMOTION_TAGS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"情绪标签必须是: {', '.join(EMOTION_TAGS)}"
        )

    for key, value in update_data.items():
        setattr(post, key, value)

    await db.flush()
    await db.refresh(post)

    return ResponseSchema(
        data=format_post_response(post)
    )


@router.delete("/{post_id}", response_model=ResponseSchema)
async def delete_post(
    post: Post = Depends(check_post_ownership),
    db: AsyncSession = Depends(get_db)
):
    """删除帖子（软删除）"""
    post.status = "deleted"
    await db.flush()

    return ResponseSchema(message="帖子已删除")


@router.post("/{post_id}/like", response_model=ResponseSchema)
async def like_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """点赞帖子"""
    # 检查帖子是否存在
    result = await db.execute(select(Post).where(Post.id == post_id, Post.status == "active"))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="帖子不存在"
        )

    # 检查是否已点赞
    result = await db.execute(
        select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="已经点赞过了"
        )

    # 创建点赞
    like = Like(user_id=current_user.id, post_id=post_id)
    db.add(like)

    # 更新计数
    post.like_count += 1
    await db.flush()

    return ResponseSchema(message="点赞成功")


@router.delete("/{post_id}/like", response_model=ResponseSchema)
async def unlike_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """取消点赞"""
    # 检查点赞是否存在
    result = await db.execute(
        select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
    like = result.scalar_one_or_none()
    if not like:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到点赞记录"
        )

    # 删除点赞
    await db.delete(like)

    # 更新计数
    result = await db.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()
    if post and post.like_count > 0:
        post.like_count -= 1

    await db.flush()

    return ResponseSchema(message="已取消点赞")
