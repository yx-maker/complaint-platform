"""
服务模块
"""
from app.services.ai_proposal import (
    AIProposalService,
    RAGProposalService,
    ProposalRequest,
    ProposalResponse,
    create_ai_service,
)
from app.services.topic_service import (
    TopicService,
    FastTopicService,
    TopicMatchResult,
    create_topic_service,
    create_fast_topic_service,
)
from app.services.embedding_service import (
    EmbeddingService,
    create_embedding_service,
)
from app.services.rag_service import (
    RAGService,
    RAGRequest,
    RAGResponse,
    SimilarCase,
    KnowledgeBase,
    create_rag_service,
    create_knowledge_base,
)
from app.services.content_moderation import (
    ContentModerationService,
    ModerationRequest,
    ModerationResponse,
    create_content_moderation_service,
)

__all__ = [
    "AIProposalService",
    "RAGProposalService",
    "ProposalRequest",
    "ProposalResponse",
    "create_ai_service",
    "TopicService",
    "FastTopicService",
    "TopicMatchResult",
    "create_topic_service",
    "create_fast_topic_service",
    "EmbeddingService",
    "create_embedding_service",
    "RAGService",
    "RAGRequest",
    "RAGResponse",
    "SimilarCase",
    "KnowledgeBase",
    "create_rag_service",
    "create_knowledge_base",
    "ContentModerationService",
    "ModerationRequest",
    "ModerationResponse",
    "create_content_moderation_service",
]
