"""
SQLAlchemy 数据模型
"""
from datetime import datetime
from uuid import uuid4
from sqlalchemy import (
    Column, String, Boolean, Text, Integer,
    DateTime, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.database import Base

# pgvector 支持（PostgreSQL 专用，SQLite 环境降级为 Text）
try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    from sqlalchemy import Text as _Text
    # 降级：用 Text 存储 JSON 数组，不支持向量检索
    Vector = None
    HAS_PGVECTOR = False


def generate_uuid():
    return str(uuid4())


class User(Base):
    """用户模型"""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    nickname = Column(String(50), nullable=False)
    avatar_url = Column(String(512), nullable=True)
    city = Column(String(50), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    posts = relationship("Post", back_populates="author", lazy="dynamic")
    comments = relationship("Comment", back_populates="author", lazy="dynamic")
    likes = relationship("Like", back_populates="user", lazy="dynamic")


class Topic(Base):
    """热门话题模型"""
    __tablename__ = "topics"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), unique=True, nullable=False, index=True)
    summary = Column(Text, nullable=False)
    post_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    posts = relationship("Post", back_populates="topic", lazy="dynamic")


class Post(Base):
    """抱怨帖子模型"""
    __tablename__ = "posts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    author_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    topic_id = Column(String(36), ForeignKey("topics.id"), nullable=True, index=True)
    is_anonymous = Column(Boolean, default=False)
    category = Column(String(20), nullable=False, index=True)
    city = Column(String(50), nullable=False, index=True)
    emotion_tag = Column(String(20), nullable=False, index=True)
    complaint_content = Column(Text, nullable=False)
    suggestion_content = Column(Text, nullable=False)
    ai_suggestion = Column(Text, nullable=True)
    status = Column(String(20), default="active", index=True)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    author = relationship("User", back_populates="posts", lazy="joined")
    topic = relationship("Topic", back_populates="posts", lazy="joined")
    comments = relationship("Comment", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")
    likes = relationship("Like", back_populates="post", lazy="dynamic", cascade="all, delete-orphan")


class Comment(Base):
    """评论模型"""
    __tablename__ = "comments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    post_id = Column(String(36), ForeignKey("posts.id"), nullable=False, index=True)
    author_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    parent_id = Column(String(36), ForeignKey("comments.id"), nullable=True, index=True)
    is_anonymous = Column(Boolean, default=False)
    status = Column(String(20), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关系
    post = relationship("Post", back_populates="comments")
    author = relationship("User", back_populates="comments", lazy="joined")
    parent = relationship("Comment", remote_side=[id], lazy="joined")


class Like(Base):
    """点赞模型"""
    __tablename__ = "likes"
    __table_args__ = (
        UniqueConstraint("user_id", "post_id", name="uq_user_post_like"),
    )

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    post_id = Column(String(36), ForeignKey("posts.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    user = relationship("User", back_populates="likes")
    post = relationship("Post", back_populates="likes")


# ==================== 内容审核日志 ====================


class ModerationLog(Base):
    """内容审核日志模型"""
    __tablename__ = "moderation_logs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    post_id = Column(String(36), ForeignKey("posts.id"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    content_type = Column(String(20), nullable=False)  # "complaint" / "suggestion"
    content = Column(Text, nullable=False)  # 被审核的原始内容
    risk_level = Column(String(10), nullable=False, index=True)  # low / medium / high
    score = Column(Integer, nullable=False)  # 0-100
    reasons = Column(Text, nullable=True)  # JSON 数组
    suggestion = Column(Text, nullable=True)  # AI 修改建议
    raw_response = Column(Text, nullable=True)  # LLM 原始响应
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关系
    post = relationship("Post", lazy="joined")
    user = relationship("User", lazy="joined")


# ==================== 向量 Embedding 模型 ====================

# 向量维度（DeepSeek embedding 维度）
EMBEDDING_DIM = 1024


if HAS_PGVECTOR:
    class Embedding(Base):
        """向量 Embedding 模型（PostgreSQL + pgvector）"""
        __tablename__ = "embeddings"
        __table_args__ = (
            Index("ix_embeddings_source", "source_type", "source_id"),
        )

        id = Column(String(36), primary_key=True, default=generate_uuid)
        source_type = Column(String(20), nullable=False, index=True)  # "post", "knowledge"
        source_id = Column(String(36), nullable=False, index=True)    # 关联的帖子/知识条目 ID
        content = Column(Text, nullable=False)                         # 原始文本
        embedding = Column(Vector(EMBEDDING_DIM), nullable=False)      # 向量
        created_at = Column(DateTime, default=datetime.utcnow)
else:
    class Embedding(Base):
        """向量 Embedding 模型（SQLite 降级版，不支持向量检索）"""
        __tablename__ = "embeddings"
        __table_args__ = (
            Index("ix_embeddings_source", "source_type", "source_id"),
        )

        id = Column(String(36), primary_key=True, default=generate_uuid)
        source_type = Column(String(20), nullable=False, index=True)
        source_id = Column(String(36), nullable=False, index=True)
        content = Column(Text, nullable=False)
        embedding = Column(Text, nullable=True)  # JSON 数组降级存储
        created_at = Column(DateTime, default=datetime.utcnow)
