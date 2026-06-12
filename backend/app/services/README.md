# AI 提案生成服务

## 功能概述

AI 提案生成服务可以根据用户输入的抱怨内容，自动生成结构化的改进提案。

### 输入

- 抱怨内容（必填）
- 分类（可选）
- 城市（可选）
- 情绪标签（可选）

### 输出

- **问题总结**：用一句话概括核心问题
- **根因分析**：分析问题产生的根本原因
- **可执行改进建议**：短期内可以实施的具体措施
- **长期优化建议**：需要长期规划的系统性解决方案

## 使用方式

### 后端 API

```python
from app.services import AIProposalService, ProposalRequest

# 创建服务实例
service = AIProposalService()

# 生成提案
request = ProposalRequest(
    complaint="深圳地铁早高峰太拥挤，经常挤不上车。",
    category="交通",
    city="深圳",
    emotion_tag="无奈"
)
proposal = await service.generate_proposal(request)

print(proposal.summary)  # 问题总结
print(proposal.root_cause)  # 根因分析
print(proposal.short_term_suggestions)  # 短期建议
print(proposal.long_term_suggestions)  # 长期建议
```

### API 端点

```
POST /api/v1/ai/generate-proposal
```

请求体：
```json
{
  "complaint": "深圳地铁早高峰太拥挤，经常挤不上车。",
  "category": "交通",
  "city": "深圳",
  "emotion_tag": "无奈"
}
```

响应：
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "summary": "深圳地铁早高峰拥挤问题严重影响市民通勤体验",
    "root_cause": "城市人口快速增加，地铁线路规划滞后；...",
    "short_term_suggestions": [
      "增加早高峰时段列车发车频次",
      "在拥挤站点实施限流措施"
    ],
    "long_term_suggestions": [
      "加快新地铁线路建设",
      "推广错峰出行政策"
    ]
  }
}
```

## 配置

### 环境变量

```bash
# OpenAI 兼容接口
LLM_API_KEY=your-api-key
LLM_API_BASE=https://api.openai.com/v1
LLM_MODEL=gpt-3.5-turbo

# 小米 API
XIAOMI_API_KEY=your-api-key
XIAOMI_API_BASE=https://api.xiaomi.com/v1
XIAOMI_MODEL=MiLM

# 本地模型 (Ollama)
LLM_API_KEY=
LLM_API_BASE=http://localhost:11434/v1
LLM_MODEL=llama2
```

## RAG 扩展

服务支持 RAG（检索增强生成）扩展，可以：

1. 检索相似案例作为参考
2. 结合知识库生成更精准的建议

```python
from app.services import RAGProposalService

# 创建 RAG 服务
rag_service = RAGProposalService(
    vector_store=your_vector_store,
    retriever=your_retriever,
    top_k=3,
)

# 使用方式相同
proposal = await rag_service.generate_proposal(request)
```

## 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                    AIProposalService                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Request   │  │   Prompt    │  │   LLM API   │        │
│  │   Parser    │─▶│  Builder    │─▶│   Caller    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
│                                               │            │
│                                               ▼            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  Response   │◀─│   Output    │◀─│   Raw       │        │
│  │  Formatter  │  │   Parser    │  │  Response   │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    RAGProposalService                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  Similar    │  │  Context    │  │  Enhanced   │        │
│  │  Case       │─▶│  Merger     │─▶│  Request    │        │
│  │  Retriever  │  │             │  │             │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
```
