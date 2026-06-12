"""
用户路由
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.database import get_db
from app.models import User, Post, Like
from app.schemas import (
    UserResponse, UserUpdate, PostResponse,
    PostListResponse, PostAuthorResponse, ResponseSchema
)
from app.auth import get_current_user
from app.dependencies import PaginationParams
import math
import httpx

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("/location")
async def detect_location(request: Request):
    """检测用户所在城市（服务端调用，自动使用服务器公网 IP）"""
    try:
        async with httpx.AsyncClient(timeout=5) as http_client:
            # 先拿公网 IP
            ip_resp = await http_client.get("https://ipapi.co/json/")
            if ip_resp.status_code != 200:
                raise Exception("ipapi failed")
            ip_data = ip_resp.json()
            ip = ip_data.get("ip", "")

            if not ip:
                raise Exception("no ip")

            # 用 ip-api.com 查中文城市名（手动解码 UTF-8）
            resp = await http_client.get(
                f"http://ip-api.com/json/{ip}?lang=zh-CN&fields=status,country,regionName,city"
            )
            if resp.status_code == 200:
                import json as json_mod
                data = json_mod.loads(resp.content.decode("utf-8"))
                if data.get("status") == "success":
                    return ResponseSchema(data={
                        "city": data.get("city", ""),
                        "region": data.get("regionName", ""),
                        "country": data.get("country", ""),
                        "ip": ip,
                    })
    except Exception:
        pass

    return ResponseSchema(
        data={"city": "", "ip": "", "message": "定位失败，请手动输入城市"}
    )


@router.get("/me", response_model=ResponseSchema)
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return ResponseSchema(
        data=UserResponse.model_validate(current_user).model_dump()
    )


@router.put("/me", response_model=ResponseSchema)
async def update_me(
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新用户信息"""
    update_data = data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(current_user, key, value)

    await db.flush()
    await db.refresh(current_user)

    return ResponseSchema(
        data=UserResponse.model_validate(current_user).model_dump()
    )


@router.get("/me/posts", response_model=ResponseSchema)
async def get_my_posts(
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取我的帖子"""
    # 获取总数
    count_query = select(func.count()).where(
        Post.author_id == current_user.id,
        Post.status == "active"
    )
    total = await db.scalar(count_query)

    # 获取帖子
    query = (
        select(Post)
        .where(Post.author_id == current_user.id, Post.status == "active")
        .order_by(Post.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    result = await db.execute(query)
    posts = result.scalars().all()

    # 格式化响应
    items = []
    for post in posts:
        author = PostAuthorResponse.model_validate(current_user).model_dump()
        items.append({
            "id": post.id,
            "author": author,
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
        })

    return ResponseSchema(
        data=PostListResponse(
            items=items,
            total=total or 0,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=math.ceil((total or 0) / pagination.page_size)
        ).model_dump()
    )


@router.get("/me/likes", response_model=ResponseSchema)
async def get_my_likes(
    pagination: PaginationParams = Depends(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取我点赞的帖子"""
    # 获取总数
    count_query = select(func.count()).where(Like.user_id == current_user.id)
    total = await db.scalar(count_query)

    # 获取点赞的帖子
    query = (
        select(Post)
        .join(Like, Like.post_id == Post.id)
        .where(Like.user_id == current_user.id, Post.status == "active")
        .order_by(Like.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.page_size)
    )
    result = await db.execute(query)
    posts = result.scalars().all()

    # 格式化响应
    items = []
    for post in posts:
        author = None
        if not post.is_anonymous:
            author_result = await db.execute(select(User).where(User.id == post.author_id))
            author_user = author_result.scalar_one_or_none()
            if author_user:
                author = PostAuthorResponse.model_validate(author_user).model_dump()

        items.append({
            "id": post.id,
            "author": author,
            "is_anonymous": post.is_anonymous,
            "category": post.category,
            "city": post.city,
            "emotion_tag": post.emotion_tag,
            "complaint_content": post.complaint_content,
            "suggestion_content": post.suggestion_content,
            "ai_suggestion": post.ai_suggestion,
            "like_count": post.like_count,
            "comment_count": post.comment_count,
            "is_liked": True,
            "created_at": post.created_at,
            "updated_at": post.updated_at
        })

    return ResponseSchema(
        data=PostListResponse(
            items=items,
            total=total or 0,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=math.ceil((total or 0) / pagination.page_size)
        ).model_dump()
    )
