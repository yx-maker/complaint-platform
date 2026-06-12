"""
FastAPI 应用主入口
"""
import os
import logging
from dotenv import load_dotenv
from pathlib import Path

# 非生产环境加载 .env 文件
_env_path = Path(__file__).resolve().parent.parent / ".env"
if os.getenv("ENVIRONMENT") != "production":
    load_dotenv(_env_path, override=True)

# 生产日志配置
log_level = logging.INFO if os.getenv("ENVIRONMENT") == "production" else logging.DEBUG
logging.basicConfig(
    level=log_level,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("app")

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.routers import auth_router, posts_router, comments_router, users_router, ai_router, topics_router, moderation_router, export_router
import time
import traceback


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 初始化数据库
    try:
        from app.database import init_db
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

    # 清理 AI 服务
    yield
    try:
        from app.services import create_ai_service
        service = create_ai_service()
        await service.close()
    except Exception:
        pass


def create_app() -> FastAPI:
    """创建FastAPI应用"""
    is_production = os.getenv("ENVIRONMENT") == "production"

    app = FastAPI(
        title="抱怨诉求表达平台",
        description="帮助普通人表达现实中的不满、吐槽和诉求",
        version="0.2.0",
        docs_url="/docs" if not is_production else None,
        redoc_url="/redoc" if not is_production else None,
        lifespan=lifespan,
    )

    # ==================== 中间件 ====================

    # CORS - 从环境变量读取允许的域名
    allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "")
    if allowed_origins_env:
        ALLOWED_ORIGINS = [o.strip() for o in allowed_origins_env.split(",") if o.strip()]
    else:
        # 开发环境默认值
        ALLOWED_ORIGINS = [
            "http://localhost:3000",
            "http://localhost:3001",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
        ]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 请求计时中间件
    @app.middleware("http")
    async def timing_middleware(request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        response.headers["X-Process-Time"] = f"{process_time:.4f}"
        return response

    # ==================== 异常处理 ====================

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "code": 42200,
                "message": "参数验证失败",
                "data": None,
                "errors": exc.errors()
            }
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled error: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "code": 50000,
                "message": "服务器内部错误" if is_production else f"服务器内部错误: {str(exc)}",
                "data": None
            }
        )

    # ==================== 路由 ====================

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(posts_router, prefix="/api/v1")
    app.include_router(comments_router, prefix="/api/v1")
    app.include_router(users_router, prefix="/api/v1")
    app.include_router(ai_router, prefix="/api/v1")
    app.include_router(topics_router, prefix="/api/v1")
    app.include_router(moderation_router, prefix="/api/v1")
    app.include_router(export_router, prefix="/api/v1")

    @app.get("/")
    async def root():
        return {
            "name": "抱怨诉求表达平台 API",
            "version": "0.2.0",
            "docs": "/docs",
            "features": [
                "用户认证",
                "诉求发布",
                "点赞评论",
                "AI提案生成",
                "热门话题聚合",
            ]
        }

    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}

    return app


# 创建应用实例
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
