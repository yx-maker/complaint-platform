"""
Embedding 向量生成服务

支持：
- DeepSeek Embedding API（默认）
- OpenAI 兼容接口

用于 RAG 检索增强生成
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.models import Embedding, EMBEDDING_DIM, HAS_PGVECTOR
import os
import json
import asyncio
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Embedding 向量生成服务

    使用 DeepSeek API 生成文本向量，支持：
    - 单条文本 embedding
    - 批量文本 embedding
    - 存入 PostgreSQL pgvector
    - 向量相似度检索
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.api_key = (
            api_key
            or os.getenv("DEEPSEEK_API_KEY", "")
            or os.getenv("LLM_API_KEY", "")
        )
        self.api_base = (
            api_base
            or os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")
        ).rstrip("/")
        self.model = (
            model
            or os.getenv("DEEPSEEK_EMBEDDING_MODEL", "deepseek-embedding")
        )
        self.dimension = EMBEDDING_DIM

    @property
    def is_configured(self) -> bool:
        """检查 embedding 服务是否已配置"""
        return bool(self.api_key)

    async def generate_embedding(self, text_content: str) -> List[float]:
        """
        生成单条文本的 embedding 向量

        Args:
            text_content: 待向量化的文本

        Returns:
            List[float]: embedding 向量（1024 维）
        """
        if not self.is_configured:
            raise Exception("DeepSeek API key not configured, embedding unavailable")

        import requests as sync_requests

        url = f"{self.api_base}/v1/embeddings"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "input": text_content,
            "encoding_format": "float",
        }

        def _do_request():
            resp = sync_requests.post(url, headers=headers, json=payload, timeout=15)
            resp.raise_for_status()
            return resp.json()

        try:
            loop = asyncio.get_event_loop()
            data = await loop.run_in_executor(None, _do_request)
            return data["data"][0]["embedding"]
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise Exception(f"Embedding 生成失败: {str(e)}")

    async def generate_embeddings_batch(
        self, texts: List[str], batch_size: int = 16
    ) -> List[List[float]]:
        """
        批量生成 embedding 向量

        Args:
            texts: 文本列表
            batch_size: 每批大小

        Returns:
            List[List[float]]: embedding 向量列表
        """
        import requests as sync_requests

        url = f"{self.api_base}/v1/embeddings"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            payload = {
                "model": self.model,
                "input": batch,
                "encoding_format": "float",
            }

            def _do_request(p=payload):
                resp = sync_requests.post(url, headers=headers, json=p, timeout=60)
                resp.raise_for_status()
                return resp.json()

            try:
                loop = asyncio.get_event_loop()
                data = await loop.run_in_executor(None, _do_request)
                # 按 index 排序确保顺序正确
                sorted_data = sorted(data["data"], key=lambda x: x["index"])
                batch_embeddings = [item["embedding"] for item in sorted_data]
                all_embeddings.extend(batch_embeddings)
            except Exception as e:
                logger.error(f"Batch embedding failed at offset {i}: {e}")
                raise

        return all_embeddings

    async def store_embedding(
        self,
        db: AsyncSession,
        source_type: str,
        source_id: str,
        content: str,
        embedding_vector: List[float],
    ):
        """
        存储 embedding 到数据库

        Args:
            db: 数据库会话
            source_type: 来源类型 ("post", "knowledge")
            source_id: 来源 ID
            content: 原始文本
            embedding_vector: embedding 向量
        """
        record = Embedding(
            source_type=source_type,
            source_id=source_id,
            content=content,
        )

        if HAS_PGVECTOR:
            record.embedding = embedding_vector
        else:
            # SQLite 降级：存储为 JSON 字符串
            record.embedding = json.dumps(embedding_vector)

        db.add(record)
        await db.flush()

    async def index_post(
        self,
        db: AsyncSession,
        post_id: str,
        complaint_content: str,
        suggestion_content: str,
    ):
        """
        为帖子生成并存储 embedding

        将 complaint + suggestion 拼接后生成向量，
        用于后续 RAG 检索相似案例。

        Args:
            db: 数据库会话
            post_id: 帖子 ID
            complaint_content: 抱怨内容
            suggestion_content: 建议内容
        """
        # 拼接文本用于 embedding
        combined_text = f"{complaint_content}\n{suggestion_content}"

        # 生成 embedding
        embedding_vector = await self.generate_embedding(combined_text)

        # 检查是否已存在
        from sqlalchemy import select
        result = await db.execute(
            select(Embedding).where(
                Embedding.source_type == "post",
                Embedding.source_id == post_id,
            )
        )
        existing = result.scalar_one_or_none()

        if existing:
            # 更新已有记录
            existing.content = combined_text
            if HAS_PGVECTOR:
                existing.embedding = embedding_vector
            else:
                existing.embedding = json.dumps(embedding_vector)
            await db.flush()
            logger.info(f"Updated embedding for post {post_id}")
        else:
            # 创建新记录
            await self.store_embedding(
                db=db,
                source_type="post",
                source_id=post_id,
                content=combined_text,
                embedding_vector=embedding_vector,
            )
            logger.info(f"Created embedding for post {post_id}")

    async def search_similar(
        self,
        db: AsyncSession,
        query_embedding: List[float],
        source_type: Optional[str] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.0,
    ) -> List[dict]:
        """
        向量相似度检索

        使用 pgvector 的余弦距离进行近邻搜索。

        Args:
            db: 数据库会话
            query_embedding: 查询向量
            source_type: 过滤来源类型
            top_k: 返回数量
            similarity_threshold: 相似度阈值（0-1，越大越相似）

        Returns:
            List[dict]: 包含 id, source_type, source_id, content, similarity 的列表
        """
        if not HAS_PGVECTOR:
            # SQLite 降级：无法做向量检索，返回空
            logger.warning("pgvector not available, skipping vector search")
            return []

        try:
            # 使用 pgvector 的余弦距离运算符 <=>
            # 1 - cosine_distance = cosine_similarity
            sql = """
                SELECT
                    id,
                    source_type,
                    source_id,
                    content,
                    1 - (embedding <=> :query_vec::vector) AS similarity
                FROM embeddings
                WHERE 1=1
            """
            params = {"query_vec": str(query_embedding), "top_k": top_k}

            if source_type:
                sql += " AND source_type = :source_type"
                params["source_type"] = source_type

            # 过滤低相似度
            if similarity_threshold > 0:
                sql += " AND (1 - (embedding <=> :query_vec::vector)) >= :threshold"
                params["threshold"] = similarity_threshold

            sql += " ORDER BY embedding <=> :query_vec::vector LIMIT :top_k"

            result = await db.execute(text(sql), params)
            rows = result.fetchall()

            return [
                {
                    "id": row[0],
                    "source_type": row[1],
                    "source_id": row[2],
                    "content": row[3],
                    "similarity": float(row[4]),
                }
                for row in rows
            ]

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []


# ==================== 工厂函数 ====================

def create_embedding_service(**kwargs) -> EmbeddingService:
    """创建 embedding 服务实例"""
    return EmbeddingService(**kwargs)
