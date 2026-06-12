"""
AI 提案生成服务

支持：
- OpenAI 兼容接口
- 小米 API
- 本地模型（Ollama 等）

未来支持 RAG 扩展
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
import httpx
import os
import json


# ==================== 数据模型 ====================

class ProposalRequest(BaseModel):
    """提案请求"""
    complaint: str  # 抱怨内容
    category: Optional[str] = None  # 分类
    city: Optional[str] = None  # 城市
    emotion_tag: Optional[str] = None  # 情绪标签


class ProposalResponse(BaseModel):
    """提案响应"""
    summary: str  # 问题总结
    root_cause: str  # 根因分析
    short_term_suggestions: List[str]  # 可执行改进建议
    long_term_suggestions: List[str]  # 长期优化建议
    raw_response: Optional[str] = None  # 原始响应


# ==================== 提示词模板 ====================

SYSTEM_PROMPT = """你是一个专业的社会问题分析师和政策建议专家。

你的任务是分析用户提出的抱怨或诉求，并生成结构化的改进提案。

请按照以下格式输出：

## 问题总结
（用一句话概括核心问题）

## 根因分析
（分析问题产生的根本原因，2-3个要点）

## 可执行改进建议
（提出短期内可以实施的具体措施，2-4条）

## 长期优化建议
（提出需要长期规划和投入的系统性解决方案，2-3条）

要求：
1. 建议要具体、可操作、有针对性
2. 语言简洁明了，避免空话套话
3. 考虑可行性和成本效益
4. 如果涉及多个利益相关方，要平衡各方诉求"""

USER_PROMPT_TEMPLATE = """请分析以下抱怨/诉求，并生成改进提案：

【抱怨内容】
{complaint}

{context}

请按照要求的格式生成结构化提案。"""


# ==================== AI 服务类 ====================

class AIProposalService:
    """
    AI 提案生成服务

    支持多种 LLM 后端：
    - OpenAI 兼容接口（默认）
    - 小米 API
    - 本地模型（Ollama 等）

    使用方法：
        service = AIProposalService()
        proposal = await service.generate_proposal(request)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None,
    ):
        # 从环境变量读取配置
        self.api_key = (
            api_key
            or os.getenv("LLM_API_KEY", "")
            or os.getenv("ANTHROPIC_AUTH_TOKEN", "")
        )
        self.api_base = (
            api_base
            or os.getenv("LLM_API_BASE", "")
            or os.getenv("ANTHROPIC_BASE_URL", "https://api.openai.com/v1")
        )
        self.model = (
            model
            or os.getenv("LLM_MODEL", "")
            or os.getenv("ANTHROPIC_MODEL", "gpt-3.5-turbo")
        )

        # 判断是否为 Anthropic 兼容接口
        self.is_anthropic = "anthropic" in self.api_base.lower()

        # HTTP 客户端
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=60.0,
                transport=httpx.AsyncHTTPTransport(retries=2),
            )
        return self._client

    async def close(self):
        """关闭客户端"""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _build_messages(self, request: ProposalRequest) -> List[Dict[str, str]]:
        """构建消息列表"""
        # 构建上下文信息
        context_parts = []
        if request.category:
            context_parts.append(f"【分类】{request.category}")
        if request.city:
            context_parts.append(f"【城市】{request.city}")
        if request.emotion_tag:
            context_parts.append(f"【情绪标签】{request.emotion_tag}")

        context = "\n".join(context_parts) if context_parts else ""

        # 构建用户消息
        user_content = USER_PROMPT_TEMPLATE.format(
            complaint=request.complaint,
            context=context,
        )

        return [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    async def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """
        调用 LLM API（供 RAGService 等外部服务复用）

        Args:
            messages: 消息列表

        Returns:
            str: 模型响应文本
        """
        import requests as sync_requests
        import asyncio

        headers = {"Content-Type": "application/json"}

        if self.is_anthropic:
            headers["x-api-key"] = self.api_key
            headers["anthropic-version"] = "2023-06-01"
            system_msg = ""
            user_messages = []
            for msg in messages:
                if msg["role"] == "system":
                    system_msg = msg["content"]
                else:
                    user_messages.append(msg)
            payload = {
                "model": self.model,
                "max_tokens": 1500,
                "messages": user_messages,
            }
            if system_msg:
                payload["system"] = system_msg
            url = f"{self.api_base}/v1/messages"
        else:
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 1500,
            }
            url = f"{self.api_base}/chat/completions"

        def _do_request():
            resp = sync_requests.post(url, headers=headers, json=payload, timeout=60)
            resp.raise_for_status()
            resp.encoding = 'utf-8'
            return resp.json()

        loop = asyncio.get_event_loop()
        data = await loop.run_in_executor(None, _do_request)

        if self.is_anthropic:
            content_blocks = data.get("content", [])
            content = ""
            for block in content_blocks:
                if block.get("type") == "text":
                    content += block.get("text", "")
        else:
            content = data["choices"][0]["message"]["content"]

        return content

    @staticmethod
    def _clean_markdown(text: str) -> str:
        """清除 Markdown 格式标记"""
        import re
        # 移除加粗标记 **text** -> text
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
        # 移除残留的不成对 ** 标记
        text = re.sub(r'\*\*', '', text)
        # 移除斜体标记 *text* -> text（但不匹配列表项的 * ）
        text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'\1', text)
        # 移除行内代码 `text` -> text
        text = re.sub(r'`(.+?)`', r'\1', text)
        return text.strip()

    @staticmethod
    def _strip_list_prefix(line: str) -> str:
        """去掉列表前缀（如 1. 2. - * • 等），保留内容"""
        import re
        # 匹配常见的列表前缀模式：数字+标点、或符号+空格
        match = re.match(r'^(?:\d+[\.\)、]\s*|[•\-\*]\s+)', line)
        if match:
            return line[match.end():].strip()
        return line.strip()

    def _parse_response(self, content: str) -> ProposalResponse:
        """解析模型响应"""
        lines = content.strip().split("\n")

        summary = ""
        root_cause = ""
        short_term = []
        long_term = []

        current_section = None

        for line in lines:
            line = line.strip()

            if not line:
                continue

            # 识别章节标题
            if "问题总结" in line:
                current_section = "summary"
                continue
            elif "根因分析" in line:
                current_section = "root_cause"
                continue
            elif "可执行改进建议" in line or "短期" in line:
                current_section = "short_term"
                continue
            elif "长期优化建议" in line or "长期" in line:
                current_section = "long_term"
                continue

            # 跳过标题标记
            if line.startswith("#"):
                continue

            # 清除 Markdown 格式
            cleaned_line = self._clean_markdown(line)

            # 提取内容
            if current_section == "summary":
                summary = cleaned_line.lstrip("：:").strip()
            elif current_section == "root_cause":
                if line.startswith(("- ", "• ", "* ", "1.", "2.", "3.")):
                    item = self._strip_list_prefix(line)
                    root_cause += self._clean_markdown(item) + "；"
                else:
                    root_cause += cleaned_line + "；"
            elif current_section == "short_term":
                if line.startswith(("- ", "• ", "* ", "1.", "2.", "3.", "4.")):
                    item = self._strip_list_prefix(line)
                    short_term.append(self._clean_markdown(item))
            elif current_section == "long_term":
                if line.startswith(("- ", "• ", "* ", "1.", "2.", "3.")):
                    item = self._strip_list_prefix(line)
                    long_term.append(self._clean_markdown(item))

        # 清理数据
        root_cause = root_cause.rstrip("；")

        # 如果解析失败，使用默认值
        if not summary:
            summary = "需要进一步分析的问题"
        if not root_cause:
            root_cause = "待深入调研"
        if not short_term:
            short_term = ["建议相关部门介入调查"]
        if not long_term:
            long_term = ["建立长效反馈机制"]

        return ProposalResponse(
            summary=summary,
            root_cause=root_cause,
            short_term_suggestions=short_term,
            long_term_suggestions=long_term,
            raw_response=content,
        )

    async def generate_proposal(self, request: ProposalRequest) -> ProposalResponse:
        """
        生成提案

        Args:
            request: 提案请求

        Returns:
            ProposalResponse: 结构化提案
        """
        import requests as sync_requests

        # 构建请求
        messages = self._build_messages(request)

        try:
            content = await self._call_llm(messages)
            return self._parse_response(content)
        except sync_requests.HTTPError as e:
            raise Exception(f"AI API 调用失败: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise Exception(f"AI 服务异常: {str(e)}")

    async def generate_suggestion(self, complaint: str) -> str:
        """
        生成简单建议（兼容旧接口）

        Args:
            complaint: 抱怨内容

        Returns:
            str: 改进建议
        """
        request = ProposalRequest(complaint=complaint)
        response = await self.generate_proposal(request)

        # 合并为简单文本
        suggestions = response.short_term_suggestions + response.long_term_suggestions
        return "；".join(suggestions)


# ==================== RAG 扩展接口 ====================

class RAGProposalService(AIProposalService):
    """
    支持 RAG 的提案生成服务

    扩展基类，增加检索增强功能。

    使用方法：
        rag_service = RAGProposalService(
            vector_store=your_vector_store,
            retriever=your_retriever,
        )
        proposal = await rag_service.generate_proposal(request)
    """

    def __init__(
        self,
        vector_store: Any = None,
        retriever: Any = None,
        top_k: int = 3,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.vector_store = vector_store
        self.retriever = retriever
        self.top_k = top_k

    async def _retrieve_context(self, query: str) -> List[str]:
        """
        检索相关上下文

        Args:
            query: 查询文本

        Returns:
            List[str]: 相关文档列表
        """
        if not self.retriever:
            return []

        try:
            # 这里实现具体的检索逻辑
            # 示例：results = await self.retriever.search(query, top_k=self.top_k)
            # return [doc.content for doc in results]
            return []
        except Exception:
            return []

    async def generate_proposal(self, request: ProposalRequest) -> ProposalResponse:
        """
        生成提案（带 RAG 增强）

        Args:
            request: 提案请求

        Returns:
            ProposalResponse: 结构化提案
        """
        # 检索相关上下文
        similar_cases = await self._retrieve_context(request.complaint)

        # 如果有相似案例，添加到上下文
        if similar_cases:
            context = "\n\n【相似案例参考】\n"
            for i, case in enumerate(similar_cases[:self.top_k], 1):
                context += f"{i}. {case}\n"

            # 修改请求，添加检索到的上下文
            enhanced_request = request.model_copy()
            enhanced_request.complaint = request.complaint + context
            return await super().generate_proposal(enhanced_request)

        return await super().generate_proposal(request)


# ==================== 工厂函数 ====================

def create_ai_service(
    service_type: str = "default",
    **kwargs,
) -> AIProposalService:
    """
    创建 AI 服务实例

    Args:
        service_type: 服务类型
            - "default": 默认 OpenAI 兼容接口
            - "xiaomi": 小米 API
            - "local": 本地模型
            - "rag": RAG 增强
        **kwargs: 其他参数

    Returns:
        AIProposalService: AI 服务实例
    """
    if service_type == "rag":
        return RAGProposalService(**kwargs)

    return AIProposalService(**kwargs)
