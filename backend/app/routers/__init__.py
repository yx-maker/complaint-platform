"""
路由模块
"""
from app.routers.auth import router as auth_router
from app.routers.posts import router as posts_router
from app.routers.comments import router as comments_router
from app.routers.users import router as users_router
from app.routers.ai import router as ai_router
from app.routers.topics import router as topics_router
from app.routers.moderation import router as moderation_router
from app.routers.export import router as export_router

__all__ = [
    "auth_router",
    "posts_router",
    "comments_router",
    "users_router",
    "ai_router",
    "topics_router",
    "moderation_router",
    "export_router",
]
