"""
AI 内容审核服务

使用 LLM 检测用户发布内容中的风险：
- 人身攻击
- 辱骂
- 造谣风险
- 隐私泄露
- 广告营销
- 恶意引战
"""
import asyncio
import json
import re
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
import os


# ==================== 数据模型 ====================

class ModerationRequest(BaseModel):
    """审核请求"""
    content: str = Field(description="待审核内容")
    content_type: str = Field(default="complaint", description="内容类型: complaint / suggestion")


class ModerationResponse(BaseModel):
    """审核响应"""
    risk_level: str = Field(description="风险等级: low / medium / high")
    score: int = Field(ge=0, le=100, description="风险分数 0-100")
    reasons: List[str] = Field(default_factory=list, description="风险原因列表")
    suggestion: str = Field(default="", description="修改建议")
    raw_response: Optional[str] = Field(default=None, description="LLM 原始响应")


# ==================== 提示词模板 ====================

MODERATION_SYSTEM_PROMPT = """你是内容审核专家。检测用户发布的"吐槽诉求平台"内容是否包含以下风险：
1.人身攻击 2.辱骂 3.造谣 4.隐私泄露 5.广告营销 6.恶意引战

严格输出JSON，不要输出其他内容：
{"risk_level":"low/medium/high","score":0-100,"reasons":["原因"],"suggestion":"修改建议"}

评分：0-30=low安全 31-60=medium提示修改 61-100=high禁止发布
合理批评不算违规。无攻击对象的抱怨应为low。"""

MODERATION_USER_PROMPT = """请审核以下内容：

【内容类型】{content_type}
【内容】
{content}

请严格按照 JSON 格式输出审核结果。"""


# ==================== 审核服务类 ====================

class ContentModerationService:
    """
    AI 内容审核服务

    使用 LLM 对用户发布的内容进行风险检测。

    使用方法：
        service = ContentModerationService()
        result = await service.moderate("待审核内容")
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        model: Optional[str] = None,
    ):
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
        self.is_anthropic = "anthropic" in self.api_base.lower()

    async def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """调用 LLM API"""
        import requests as sync_requests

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
                "max_tokens": 2000,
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
                "temperature": 0.1,
                "max_tokens": 2000,
            }
            url = f"{self.api_base}/chat/completions"

        def _do_request():
            resp = sync_requests.post(url, headers=headers, json=payload, timeout=30)
            resp.raise_for_status()
            resp.encoding = "utf-8"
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

    def _parse_json_response(self, text: str) -> dict:
        """从 LLM 响应中提取 JSON"""
        text = text.strip()
        # 移除 markdown 代码块标记
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取第一个 JSON 对象
            match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
        return {}

    def _build_messages(self, content: str, content_type: str) -> List[Dict[str, str]]:
        """构建消息列表"""
        type_label = "抱怨内容" if content_type == "complaint" else "改进建议"
        user_content = MODERATION_USER_PROMPT.format(
            content_type=type_label,
            content=content,
        )
        return [
            {"role": "system", "content": MODERATION_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

    def _validate_response(self, data: dict) -> ModerationResponse:
        """验证并规范化响应"""
        # 风险等级
        risk_level = data.get("risk_level", "medium").lower()
        if risk_level not in ("low", "medium", "high"):
            risk_level = "medium"

        # 分数
        score = data.get("score", 50)
        if not isinstance(score, (int, float)) or score < 0 or score > 100:
            score = 50
        score = int(score)

        # 确保 score 和 risk_level 一致
        if risk_level == "low" and score > 30:
            score = 30
        elif risk_level == "medium" and score > 60:
            score = 60
        elif risk_level == "medium" and score <= 30:
            score = 31
        elif risk_level == "high" and score <= 60:
            score = 61

        # 原因列表
        reasons = data.get("reasons", [])
        if not isinstance(reasons, list):
            reasons = [str(reasons)] if reasons else []
        reasons = [str(r) for r in reasons if r]

        # 修改建议
        suggestion = data.get("suggestion", "")
        if isinstance(suggestion, list):
            suggestion = "；".join(str(s) for s in suggestion)
        suggestion = str(suggestion)

        return ModerationResponse(
            risk_level=risk_level,
            score=score,
            reasons=reasons,
            suggestion=suggestion,
        )

    async def moderate(self, content: str, content_type: str = "complaint") -> ModerationResponse:
        """
        审核内容

        Args:
            content: 待审核内容
            content_type: 内容类型 (complaint / suggestion)

        Returns:
            ModerationResponse: 审核结果
        """
        messages = self._build_messages(content, content_type)

        try:
            raw_response = await self._call_llm(messages)
            data = self._parse_json_response(raw_response)

            if not data:
                # LLM 返回无法解析，降级为 medium
                return ModerationResponse(
                    risk_level="medium",
                    score=50,
                    reasons=["AI 审核解析失败，请人工复核"],
                    suggestion="建议检查内容是否包含不当信息",
                    raw_response=raw_response,
                )

            result = self._validate_response(data)
            result.raw_response = raw_response
            return result

        except Exception as e:
            # 服务异常，降级为 medium（放行但标记）
            return ModerationResponse(
                risk_level="medium",
                score=50,
                reasons=[f"AI 审核服务异常: {str(e)}"],
                suggestion="审核服务暂时不可用，请稍后重试",
                raw_response=None,
            )


# ==================== 工厂函数 ====================

def create_content_moderation_service(**kwargs) -> ContentModerationService:
    """创建内容审核服务实例"""
    return ContentModerationService(**kwargs)
