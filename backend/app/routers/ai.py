"""
AI 提案生成路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models import User
from app.auth import get_current_user
from app.schemas import ResponseSchema
from app.services import (
    AIProposalService,
    ProposalRequest,
    ProposalResponse,
    create_ai_service,
    RAGService,
    RAGRequest,
    create_rag_service,
)
from pydantic import BaseModel, Field
from typing import Optional, List
import os

router = APIRouter(prefix="/ai", tags=["AI提案"])


# ==================== 请求/响应模型 ====================

class GenerateProposalRequest(BaseModel):
    """生成提案请求"""
    complaint: str = Field(min_length=10, max_length=2000, description="抱怨内容")
    category: Optional[str] = Field(default=None, description="分类")
    city: Optional[str] = Field(default=None, description="城市")
    emotion_tag: Optional[str] = Field(default=None, description="情绪标签")


class ProposalData(BaseModel):
    """提案数据"""
    summary: str = Field(description="问题总结")
    root_cause: str = Field(description="根因分析")
    short_term_suggestions: List[str] = Field(description="可执行改进建议")
    long_term_suggestions: List[str] = Field(description="长期优化建议")


class GenerateSuggestionRequest(BaseModel):
    """生成简单建议请求"""
    complaint: str = Field(min_length=10, max_length=2000, description="抱怨内容")


class SuggestionData(BaseModel):
    """建议数据"""
    suggestion: str = Field(description="改进建议")


class RAGProposalRequest(BaseModel):
    """RAG 增强提案请求"""
    complaint: str = Field(min_length=10, max_length=2000, description="抱怨内容")
    category: Optional[str] = Field(default=None, description="分类")
    city: Optional[str] = Field(default=None, description="城市")
    emotion_tag: Optional[str] = Field(default=None, description="情绪标签")
    top_k: int = Field(default=5, ge=1, le=10, description="检索相似案例数量")


class SimilarCaseData(BaseModel):
    """相似案例数据"""
    source_id: str
    content: str
    similarity: float


class RAGProposalData(BaseModel):
    """RAG 提案数据"""
    summary: str = Field(description="问题总结")
    root_cause: str = Field(description="根因分析")
    short_term_suggestions: List[str] = Field(description="可执行改进建议")
    long_term_suggestions: List[str] = Field(description="长期优化建议")
    similar_cases: List[SimilarCaseData] = Field(description="检索到的相似案例")
    rag_enhanced: bool = Field(description="是否使用了 RAG 增强")


# ==================== 依赖注入 ====================

def get_ai_service() -> AIProposalService:
    """获取 AI 服务实例"""
    return create_ai_service()


# ==================== 路由 ====================

@router.post("/generate-proposal", response_model=ResponseSchema)
async def generate_proposal(
    request: GenerateProposalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ai_service: AIProposalService = Depends(get_ai_service),
):
    """
    生成完整提案

    输入抱怨内容，返回结构化的改进提案：
    - 问题总结
    - 根因分析
    - 可执行改进建议
    - 长期优化建议
    """
    try:
        # 构建请求
        proposal_request = ProposalRequest(
            complaint=request.complaint,
            category=request.category,
            city=request.city,
            emotion_tag=request.emotion_tag,
        )

        # 生成提案
        proposal = await ai_service.generate_proposal(proposal_request)

        return ResponseSchema(
            data=ProposalData(
                summary=proposal.summary,
                root_cause=proposal.root_cause,
                short_term_suggestions=proposal.short_term_suggestions,
                long_term_suggestions=proposal.long_term_suggestions,
            ).model_dump()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI 服务暂时不可用: {str(e)}"
        )


@router.post("/generate-suggestion", response_model=ResponseSchema)
async def generate_suggestion(
    request: GenerateSuggestionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    ai_service: AIProposalService = Depends(get_ai_service),
):
    """
    生成简单建议

    输入抱怨内容，返回改进建议文本
    """
    try:
        suggestion = await ai_service.generate_suggestion(request.complaint)

        return ResponseSchema(
            data=SuggestionData(suggestion=suggestion).model_dump()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI 服务暂时不可用: {str(e)}"
        )


@router.post("/generate-rag-proposal", response_model=ResponseSchema)
async def generate_rag_proposal(
    request: RAGProposalRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    RAG 检索增强生成提案

    流程：
    1. DeepSeek 生成 embedding
    2. pgvector 检索历史最相似诉求 Top-K
    3. 拼接上下文（历史案例 + 当前诉求）
    4. 调用小米 LLM 生成结构化提案

    比普通 generate-proposal 更精准，因为参考了历史相似案例。
    """
    try:
        rag_service = create_rag_service(db)

        rag_request = RAGRequest(
            complaint=request.complaint,
            category=request.category,
            city=request.city,
            emotion_tag=request.emotion_tag,
            top_k=request.top_k,
        )

        response = await rag_service.generate(rag_request)

        return ResponseSchema(
            data=RAGProposalData(
                summary=response.summary,
                root_cause=response.root_cause,
                short_term_suggestions=response.short_term_suggestions,
                long_term_suggestions=response.long_term_suggestions,
                similar_cases=[
                    SimilarCaseData(
                        source_id=case.source_id,
                        content=case.content,
                        similarity=case.similarity,
                    )
                    for case in response.similar_cases
                ],
                rag_enhanced=response.rag_enhanced,
            ).model_dump()
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"RAG AI 服务暂时不可用: {str(e)}"
        )


@router.get("/health")
async def ai_health_check():
    """AI 服务健康检查"""
    api_key = (
        os.getenv("LLM_API_KEY", "")
        or os.getenv("ANTHROPIC_AUTH_TOKEN", "")
        or os.getenv("XIAOMI_API_KEY", "")
    )
    api_base = (
        os.getenv("LLM_API_BASE", "")
        or os.getenv("ANTHROPIC_BASE_URL", "https://api.openai.com/v1")
    )
    model = (
        os.getenv("LLM_MODEL", "")
        or os.getenv("ANTHROPIC_MODEL", "gpt-3.5-turbo")
    )

    return {
        "status": "healthy",
        "config": {
            "api_base": api_base,
            "model": model,
            "has_api_key": bool(api_key),
        }
    }


@router.get("/debug-env")
async def debug_env():
    """Debug endpoint to check environment variables and network"""
    import os
    import socket
    import requests as sync_requests

    host = "token-plan-cn.xiaomimimo.com"
    dns_result = "unknown"
    http_result = "unknown"

    try:
        addr = socket.getaddrinfo(host, 443)
        dns_result = str(addr[0][4])
    except Exception as e:
        dns_result = f"ERROR: {e}"

    try:
        resp = sync_requests.get(f"https://{host}", timeout=10)
        http_result = f"Status: {resp.status_code}"
    except Exception as e:
        http_result = f"ERROR: {type(e).__name__}: {e}"

    return {
        "dns": dns_result,
        "http": http_result,
        "LLM_API_KEY": os.getenv("LLM_API_KEY", "NOT SET")[:20],
        "LLM_API_BASE": os.getenv("LLM_API_BASE", "NOT SET"),
        "LLM_MODEL": os.getenv("LLM_MODEL", "NOT SET"),
    }
