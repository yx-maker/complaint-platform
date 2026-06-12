"""
认证路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import User
from app.schemas import (
    UserRegister, UserLogin, UserResponse,
    TokenResponse, ResponseSchema
)
from app.auth import (
    hash_password, verify_password,
    create_access_token, create_refresh_token,
    verify_token, get_current_user
)

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=ResponseSchema, status_code=201)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    """用户注册"""
    # 检查用户名是否已存在
    result = await db.execute(select(User).where(User.username == data.username))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="用户名已存在"
        )

    # 检查邮箱是否已存在
    result = await db.execute(select(User).where(User.email == data.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="邮箱已被注册"
        )

    # 创建用户
    user = User(
        username=data.username,
        email=data.email,
        password_hash=hash_password(data.password),
        nickname=data.nickname,
        city=data.city
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)

    return ResponseSchema(
        data=UserResponse.model_validate(user).model_dump()
    )


@router.post("/login", response_model=ResponseSchema)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """用户登录"""
    # 查找用户
    result = await db.execute(select(User).where(User.email == data.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="账号已被禁用"
        )

    # 生成令牌
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)

    return ResponseSchema(
        data=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=900
        ).model_dump()
    )


@router.post("/refresh", response_model=ResponseSchema)
async def refresh_token(refresh_token: str, db: AsyncSession = Depends(get_db)):
    """刷新访问令牌"""
    payload = verify_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的刷新令牌"
        )

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用"
        )

    # 生成新令牌
    new_access_token = create_access_token(user.id)
    new_refresh_token = create_refresh_token(user.id)

    return ResponseSchema(
        data=TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            expires_in=900
        ).model_dump()
    )


@router.get("/me", response_model=ResponseSchema)
async def get_me(current_user: User = Depends(get_current_user)):
    """获取当前用户信息"""
    return ResponseSchema(
        data=UserResponse.model_validate(current_user).model_dump()
    )
