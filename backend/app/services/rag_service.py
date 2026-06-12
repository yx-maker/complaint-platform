"""
RAG 检索增强生成服务

流程：
1. 用户输入抱怨 → DeepSeek 生成 embedding
2. pgvector 检索历史最相似诉求 Top5
3. 拼接上下文（历史案例 + 当前诉求）
4. 调用小米 LLM 生成结构化提案

支持知识库扩展：source_type 区分 "post"（用户诉求）和 "knowledge"（知识库条目）
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.embedding_service import EmbeddingService
from app.services.ai_proposal import AIProposalService
import logging

logger = logging.getLogger(__name__)


# ==================== 数据模型 ====================

class RAGRequest(BaseModel):
    """RAG 请求"""
    complaint: str                              # 抱怨内容
    category: Optional[str] = None              # 分类
    city: Optional[str] = None                  # 城市
    emotion_tag: Optional[str] = None           # 情绪标签
    top_k: int = 5                              # 检索数量
    similarity_threshold: float = 0.3           # 相似度阈值


class SimilarCase(BaseModel):
    """相似案例"""
    source_id: str
    content: str
    similarity: float


class RAGResponse(BaseModel):
    """RAG 响应"""
    summary: str                                # 问题总结
    root_cause: str                             # 根因分析
    short_term_suggestions: List[str]           # 短期建议
    long_term_suggestions: List[str]            # 长期建议
    similar_cases: List[SimilarCase]            # 检索到的相似案例
    rag_enhanced: bool                          # 是否使用了 RAG 增强


# ==================== 提示词模板 ====================

RAG_SYSTEM_PROMPT = """你是一个专业的社会问题分析师和政策建议专家。

你的任务是结合历史相似案例，分析用户提出的抱怨或诉求，并生成结构化的改进提案。

请按照以下格式输出：

## 问题总结
（用一句话概括核心问题）

## 根因分析
（结合历史案例，分析问题产生的根本原因，2-3个要点）

## 可执行改进建议
（参考历史案例的成功经验，提出短期内可以实施的具体措施，2-4条）

## 长期优化建议
（提出需要长期规划和投入的系统性解决方案，2-3条）

要求：
1. 建议要具体、可操作、有针对性
2. 语言简洁明了，避免空话套话
3. 考虑可行性和成本效益
4. 结合历史案例中的共性问题和已有解决方案
5. 如果涉及多个利益相关方，要平衡各方诉求"""

RAG_USER_PROMPT_TEMPLATE = """请结合以下历史相似案例，分析当前抱怨并生成改进提案：

【历史相似案例】
{similar_cases_text}

【当前抱怨内容】
{complaint}
{context}

请结合历史案例中的共性问题和已有经验，按照要求的格式生成结构化提案。"""

NO_RAG_USER_PROMPT_TEMPLATE = """请分析以下抱怨/诉求，并生成改进提案：

【抱怨内容】
{complaint}
{context}

请按照要求的格式生成结构化提案。"""


# ==================== RAG 服务 ====================

class RAGService:
    """
    RAG 检索增强生成服务

    整合 embedding 检索 + LLM 生成，提供比普通 Prompt 更精准的提案。

    使用方法：
        rag_service = RAGService(db)
        response = await rag_service.generate(request)
    """

    def __init__(self, db: AsyncSession):
        """
        Args:
            db: 数据库会话（用于向量检索）
        """
        self.db = db
        self.embedding_service = EmbeddingService()
        self.llm_service = AIProposalService()

    async def _retrieve_similar_cases(
        self,
        complaint: str,
        top_k: int = 5,
        similarity_threshold: float = 0.3,
    ) -> List[SimilarCase]:
        """
        检索相似案例

        Args:
            complaint: 当前抱怨内容
            top_k: 返回数量
            similarity_threshold: 相似度阈值

        Returns:
            List[SimilarCase]: 相似案例列表
        """
        # 快速检查：embedding 服务是否可用
        if not self.embedding_service.is_configured:
            logger.info("Embedding service not configured, skipping vector retrieval")
            return []

        try:
            # 1. 生成查询向量
            query_embedding = await self.embedding_service.generate_embedding(complaint)

            # 2. 向量检索
            results = await self.embedding_service.search_similar(
                db=self.db,
                query_embedding=query_embedding,
                source_type="post",  # 只检索用户诉求
                top_k=top_k,
                similarity_threshold=similarity_threshold,
            )

            # 3. 转换为 SimilarCase
            cases = []
            for r in results:
                cases.append(SimilarCase(
                    source_id=r["source_id"],
                    content=r["content"],
                    similarity=round(r["similarity"], 4),
                ))

            return cases

        except Exception as e:
            logger.warning(f"Similar case retrieval failed: {e}")
            return []

    def _build_context_text(
        self,
        category: Optional[str],
        city: Optional[str],
        emotion_tag: Optional[str],
    ) -> str:
        """构建上下文信息"""
        parts = []
        if category:
            parts.append(f"【分类】{category}")
        if city:
            parts.append(f"【城市】{city}")
        if emotion_tag:
            parts.append(f"【情绪标签】{emotion_tag}")
        return "\n".join(parts) if parts else ""

    def _build_similar_cases_text(self, cases: List[SimilarCase]) -> str:
        """构建相似案例文本"""
        if not cases:
            return "（暂无历史相似案例）"

        lines = []
        for i, case in enumerate(cases, 1):
            # 截取前 200 字避免 prompt 过长
            content_preview = case.content[:200]
            if len(case.content) > 200:
                content_preview += "..."
            lines.append(
                f"案例{i}（相似度: {case.similarity:.0%}）:\n{content_preview}"
            )
        return "\n\n".join(lines)

    def _parse_response(self, content: str) -> dict:
        """解析 LLM 响应（复用 AIProposalService 的解析逻辑）"""
        return self.llm_service._parse_response(content)

    async def generate(self, request: RAGRequest) -> RAGResponse:
        """
        RAG 增强生成

        完整流程：
        1. embedding 检索相似案例
        2. 拼接上下文
        3. 调用 LLM 生成提案

        Args:
            request: RAG 请求

        Returns:
            RAGResponse: 结构化 RAG 响应
        """
        # 1. 检索相似案例
        similar_cases = await self._retrieve_similar_cases(
            complaint=request.complaint,
            top_k=request.top_k,
            similarity_threshold=request.similarity_threshold,
        )

        rag_enhanced = len(similar_cases) > 0

        # 2. 构建 prompt
        context = self._build_context_text(
            request.category, request.city, request.emotion_tag
        )

        if rag_enhanced:
            # RAG 增强 prompt
            similar_cases_text = self._build_similar_cases_text(similar_cases)
            user_content = RAG_USER_PROMPT_TEMPLATE.format(
                similar_cases_text=similar_cases_text,
                complaint=request.complaint,
                context=f"\n{context}" if context else "",
            )
        else:
            # 普通 prompt（降级）
            user_content = NO_RAG_USER_PROMPT_TEMPLATE.format(
                complaint=request.complaint,
                context=f"\n{context}" if context else "",
            )

        messages = [
            {"role": "system", "content": RAG_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

        # 3. 调用 LLM
        try:
            content = await self.llm_service._call_llm(messages)
            parsed = self._parse_response(content)
            # _parse_response 返回 ProposalResponse 对象
            summary = parsed.summary if hasattr(parsed, 'summary') else parsed.get("summary", "")
            root_cause = parsed.root_cause if hasattr(parsed, 'root_cause') else parsed.get("root_cause", "")
            short_term = parsed.short_term_suggestions if hasattr(parsed, 'short_term_suggestions') else parsed.get("short_term", [])
            long_term = parsed.long_term_suggestions if hasattr(parsed, 'long_term_suggestions') else parsed.get("long_term", [])
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            # 降级：使用非 RAG 的 AIProposalService
            from app.services.ai_proposal import ProposalRequest
            fallback_request = ProposalRequest(
                complaint=request.complaint,
                category=request.category,
                city=request.city,
                emotion_tag=request.emotion_tag,
            )
            fallback_response = await self.llm_service.generate_proposal(fallback_request)
            summary = fallback_response.summary
            root_cause = fallback_response.root_cause
            short_term = fallback_response.short_term_suggestions
            long_term = fallback_response.long_term_suggestions
            rag_enhanced = False

        return RAGResponse(
            summary=summary or "需要进一步分析的问题",
            root_cause=root_cause or "待深入调研",
            short_term_suggestions=short_term or ["建议相关部门介入调查"],
            long_term_suggestions=long_term or ["建立长效反馈机制"],
            similar_cases=similar_cases,
            rag_enhanced=rag_enhanced,
        )


# ==================== 知识库扩展接口 ====================

class KnowledgeBase:
    """
    知识库管理

    支持向 embeddings 表插入知识库条目（source_type="knowledge"），
    用于 RAG 检索时补充领域知识。
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_service = EmbeddingService()

    async def add_knowledge(
        self,
        knowledge_id: str,
        content: str,
    ):
        """
        添加知识库条目

        Args:
            knowledge_id: 知识条目 ID
            content: 知识内容
        """
        embedding_vector = await self.embedding_service.generate_embedding(content)
        await self.embedding_service.store_embedding(
            db=self.db,
            source_type="knowledge",
            source_id=knowledge_id,
            content=content,
            embedding_vector=embedding_vector,
        )
        logger.info(f"Added knowledge entry: {knowledge_id}")

    async def search_knowledge(
        self,
        query: str,
        top_k: int = 3,
    ) -> List[dict]:
        """
        检索相关知识

        Args:
            query: 查询文本
            top_k: 返回数量

        Returns:
            List[dict]: 相关知识条目
        """
        query_embedding = await self.embedding_service.generate_embedding(query)
        return await self.embedding_service.search_similar(
            db=self.db,
            query_embedding=query_embedding,
            source_type="knowledge",
            top_k=top_k,
        )


# ==================== 工厂函数 ====================

def create_rag_service(db: AsyncSession) -> RAGService:
    """创建 RAG 服务实例"""
    return RAGService(db=db)


def create_knowledge_base(db: AsyncSession) -> KnowledgeBase:
    """创建知识库实例"""
    return KnowledgeBase(db=db)
