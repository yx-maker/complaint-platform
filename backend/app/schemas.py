"""
Pydantic 数据验证模型
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


# ==================== 通用响应 ====================

class ResponseSchema(BaseModel):
    """统一响应格式"""
    code: int = Field(default=0, description="状态码，0表示成功")
    message: str = Field(default="success", description="状态消息")
    data: Optional[dict] = None


# ==================== 用户相关 ====================

class UserRegister(BaseModel):
    """用户注册"""
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    nickname: str = Field(min_length=2, max_length=50)
    city: Optional[str] = Field(default=None, max_length=50)


class UserLogin(BaseModel):
    """用户登录"""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """用户信息响应"""
    id: str
    username: str
    nickname: str
    email: str
    avatar_url: Optional[str] = None
    city: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    """更新用户信息"""
    nickname: Optional[str] = Field(default=None, min_length=2, max_length=50)
    city: Optional[str] = Field(default=None, max_length=50)
    avatar_url: Optional[str] = Field(default=None, max_length=512)


class TokenResponse(BaseModel):
    """令牌响应"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


# ==================== 帖子相关 ====================

# 分类常量
CATEGORIES = ["民生", "职场", "教育", "消费", "交通", "租房", "数码", "城市基建", "其他"]
EMOTION_TAGS = ["愤怒", "无奈", "失望", "憋屈"]


class PostCreate(BaseModel):
    """创建帖子"""
    category: str
    city: str = Field(min_length=1, max_length=50)
    is_anonymous: bool = Field(default=False)
    emotion_tag: str
    complaint_content: str = Field(min_length=10, max_length=2000)
    suggestion_content: str = Field(min_length=10, max_length=2000)


class PostUpdate(BaseModel):
    """更新帖子"""
    category: Optional[str] = None
    city: Optional[str] = Field(default=None, max_length=50)
    is_anonymous: Optional[bool] = None
    emotion_tag: Optional[str] = None
    complaint_content: Optional[str] = Field(default=None, min_length=10, max_length=2000)
    suggestion_content: Optional[str] = Field(default=None, min_length=10, max_length=2000)


class PostAuthorResponse(BaseModel):
    """帖子作者"""
    id: str
    nickname: str
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class PostResponse(BaseModel):
    """帖子响应"""
    id: str
    author: Optional[PostAuthorResponse] = None
    topic_id: Optional[str] = None
    topic_name: Optional[str] = None
    is_anonymous: bool
    category: str
    city: str
    emotion_tag: str
    complaint_content: str
    suggestion_content: str
    ai_suggestion: Optional[str] = None
    like_count: int
    comment_count: int
    is_liked: bool = False
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PostListResponse(BaseModel):
    """帖子列表响应"""
    items: List[PostResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ==================== 评论相关 ====================

class CommentCreate(BaseModel):
    """创建评论"""
    content: str = Field(min_length=1, max_length=500)
    parent_id: Optional[str] = None
    is_anonymous: bool = Field(default=False)


class CommentUpdate(BaseModel):
    """更新评论"""
    content: str = Field(min_length=1, max_length=500)


class CommentAuthorResponse(BaseModel):
    """评论作者"""
    id: str
    nickname: str
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class CommentResponse(BaseModel):
    """评论响应"""
    id: str
    post_id: str
    author: Optional[CommentAuthorResponse] = None
    is_anonymous: bool
    content: str
    parent_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CommentListResponse(BaseModel):
    """评论列表响应"""
    items: List[CommentResponse]
    total: int
    page: int
    page_size: int


# ==================== 话题相关 ====================

class TopicResponse(BaseModel):
    """话题响应"""
    id: str
    name: str
    summary: str
    post_count: int
    total_likes: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


class TopicListResponse(BaseModel):
    """话题列表响应"""
    items: List[TopicResponse]
    total: int


# ==================== 内容审核相关 ====================

class ModerationResult(BaseModel):
    """内容审核结果"""
    risk_level: str = Field(description="风险等级: low / medium / high")
    score: int = Field(ge=0, le=100, description="风险分数 0-100")
    reasons: List[str] = Field(default_factory=list, description="风险原因列表")
    suggestion: str = Field(default="", description="修改建议")


class ModerationLogResponse(BaseModel):
    """审核日志响应"""
    id: str
    post_id: Optional[str] = None
    user_id: str
    content_type: str
    content: str
    risk_level: str
    score: int
    reasons: List[str] = []
    suggestion: str = ""
    created_at: datetime

    class Config:
        from_attributes = True
