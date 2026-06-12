"""添加热门话题聚合系统 + RAG 向量检索

Revision ID: 001_add_topics
Revises:
Create Date: 2026-06-10

功能：
- 创建 topics 表（热门话题）
- 在 posts 表添加 topic_id 外键
- 启用 pgvector 扩展
- 创建 embeddings 表（向量 embedding 存储）
- 创建相关索引
"""
from alembic import op
import sqlalchemy as sa

# 尝试导入 pgvector（PostgreSQL 环境）
try:
    from pgvector.sqlalchemy import Vector
    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False


# revision identifiers
revision = "001_add_topics"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. 启用 pgvector 扩展
    if HAS_PGVECTOR:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # 2. 创建 topics 表
    op.create_table(
        "topics",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(100), unique=True, nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("post_count", sa.Integer, server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_topics_name", "topics", ["name"], unique=True)
    op.create_index("ix_topics_post_count", "topics", ["post_count"])

    # 3. 在 posts 表添加 topic_id 列
    op.add_column(
        "posts",
        sa.Column("topic_id", sa.String(36), sa.ForeignKey("topics.id"), nullable=True),
    )
    op.create_index("ix_posts_topic_id", "posts", ["topic_id"])

    # 4. 创建 embeddings 表（向量存储）
    if HAS_PGVECTOR:
        op.create_table(
            "embeddings",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("source_type", sa.String(20), nullable=False),
            sa.Column("source_id", sa.String(36), nullable=False),
            sa.Column("content", sa.Text, nullable=False),
            sa.Column("embedding", Vector(1024), nullable=False),
            sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        )
    else:
        op.create_table(
            "embeddings",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("source_type", sa.String(20), nullable=False),
            sa.Column("source_id", sa.String(36), nullable=False),
            sa.Column("content", sa.Text, nullable=False),
            sa.Column("embedding", sa.Text, nullable=True),
            sa.Column("created_at", sa.DateTime, server_default=sa.func.now(), nullable=False),
        )

    op.create_index("ix_embeddings_source", "embeddings", ["source_type", "source_id"])
    op.create_index("ix_embeddings_source_type", "embeddings", ["source_type"])
    op.create_index("ix_embeddings_source_id", "embeddings", ["source_id"])


def downgrade() -> None:
    # 1. 删除 embeddings 表
    op.drop_index("ix_embeddings_source_id", table_name="embeddings")
    op.drop_index("ix_embeddings_source_type", table_name="embeddings")
    op.drop_index("ix_embeddings_source", table_name="embeddings")
    op.drop_table("embeddings")

    # 2. 删除 posts 表的 topic_id
    op.drop_index("ix_posts_topic_id", table_name="posts")
    op.drop_column("posts", "topic_id")

    # 3. 删除 topics 表
    op.drop_index("ix_topics_post_count", table_name="topics")
    op.drop_index("ix_topics_name", table_name="topics")
    op.drop_table("topics")
