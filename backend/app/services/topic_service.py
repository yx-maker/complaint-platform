"""
热门话题聚合服务

功能：
1. 发布诉求时，AI 自动生成主题名称和问题摘要
2. 与已有话题进行相似度匹配
3. 相似度 > 80% 归入已有话题，否则创建新话题
"""
from typing import Optional, List, Dict
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models import Topic, Post
import os
import json
import asyncio
import re


# ==================== 数据模型 ====================

class TopicMatchResult(BaseModel):
    """话题匹配结果"""
    topic_id: Optional[str] = None
    topic_name: str
    summary: str
    is_new: bool
    similarity: float = 0.0


# ==================== 提示词 ====================

TOPIC_EXTRACTION_PROMPT = """你是一个话题分析专家。你的任务是从用户发布的抱怨/诉求中提取核心话题。

请分析以下抱怨内容，生成一个简洁的话题名称和问题摘要。

要求：
1. 话题名称：用 "#话题名" 格式，简短有力，不超过15个字
2. 问题摘要：用一句话概括核心问题，不超过50字
3. 话题名称要具有概括性，能涵盖相似的抱怨

【抱怨内容】
{complaint}

【分类】{category}
【城市】{city}

请严格按以下 JSON 格式返回，不要添加任何其他文字：
{{"topic_name": "#话题名", "summary": "问题摘要"}}"""


TOPIC_SIMILARITY_PROMPT = """你是一个话题匹配专家。判断以下两个话题是否属于同一类问题。

【话题A】{topic_a}
【话题A摘要】{summary_a}

【话题B】{topic_b}
【话题B摘要】{summary_b}

请判断这两个话题的相似度（0-100），并严格按以下 JSON 格式返回：
{{"similarity": 85, "reason": "简要说明"}}

判断标准：
- 核心问题相同 > 相似度 90+
- 问题领域相同但具体表现不同 > 相似度 60-85
- 完全不同的话题 > 相似度 < 50"""


# ==================== 话题服务 ====================

class TopicService:
    """话题聚合服务"""

    def __init__(self):
        self.api_key = (
            os.getenv("LLM_API_KEY", "")
            or os.getenv("ANTHROPIC_AUTH_TOKEN", "")
        )
        self.api_base = (
            os.getenv("LLM_API_BASE", "")
            or os.getenv("ANTHROPIC_BASE_URL", "https://api.openai.com/v1")
        )
        self.model = (
            os.getenv("LLM_MODEL", "")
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
                "max_tokens": 500,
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
                "temperature": 0.3,
                "max_tokens": 500,
            }
            url = f"{self.api_base}/chat/completions"

        def _do_request():
            resp = sync_requests.post(url, headers=headers, json=payload, timeout=30)
            resp.raise_for_status()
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
        # 尝试直接解析
        text = text.strip()
        # 移除 markdown 代码块标记
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取 JSON 部分
            match = re.search(r'\{[^{}]+\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
        return {}

    async def extract_topic(
        self,
        complaint: str,
        category: str = "",
        city: str = "",
    ) -> dict:
        """
        从抱怨内容中提取话题名称和摘要

        Args:
            complaint: 抱怨内容
            category: 分类
            city: 城市

        Returns:
            dict: {"topic_name": str, "summary": str}
        """
        prompt = TOPIC_EXTRACTION_PROMPT.format(
            complaint=complaint,
            category=category,
            city=city,
        )

        messages = [
            {"role": "system", "content": "你是一个专业的话题分析专家，只返回 JSON 格式的结果。"},
            {"role": "user", "content": prompt},
        ]

        content = await self._call_llm(messages)
        result = self._parse_json_response(content)

        topic_name = result.get("topic_name", "")
        summary = result.get("summary", "")

        # 清理话题名称
        if topic_name:
            # 确保有 # 前缀
            if not topic_name.startswith("#"):
                topic_name = f"#{topic_name}"
            # 限制长度
            if len(topic_name) > 20:
                topic_name = topic_name[:20]

        if not topic_name:
            topic_name = f"#{category}问题" if category else "#其他问题"
        if not summary:
            summary = complaint[:50] + "..." if len(complaint) > 50 else complaint

        return {"topic_name": topic_name, "summary": summary}

    async def check_similarity(
        self,
        topic_a_name: str,
        topic_a_summary: str,
        topic_b_name: str,
        topic_b_summary: str,
    ) -> float:
        """
        检查两个话题的相似度

        Returns:
            float: 0-100 的相似度分数
        """
        prompt = TOPIC_SIMILARITY_PROMPT.format(
            topic_a=topic_a_name,
            summary_a=topic_a_summary,
            topic_b=topic_b_name,
            summary_b=topic_b_summary,
        )

        messages = [
            {"role": "system", "content": "你是一个话题匹配专家，只返回 JSON 格式的结果。"},
            {"role": "user", "content": prompt},
        ]

        try:
            content = await self._call_llm(messages)
            result = self._parse_json_response(content)
            return float(result.get("similarity", 0))
        except Exception:
            return 0.0

    async def match_or_create_topic(
        self,
        db: AsyncSession,
        complaint: str,
        category: str = "",
        city: str = "",
    ) -> TopicMatchResult:
        """
        匹配或创建话题

        核心逻辑：
        1. AI 提取话题名称和摘要
        2. 查找所有已有话题，逐一对比相似度
        3. 相似度 > 80% 归入已有话题
        4. 否则创建新话题

        Args:
            db: 数据库会话
            complaint: 抱怨内容
            category: 分类
            city: 城市

        Returns:
            TopicMatchResult
        """
        # 1. AI 提取话题
        extracted = await self.extract_topic(complaint, category, city)
        new_topic_name = extracted["topic_name"]
        new_summary = extracted["summary"]

        # 2. 查找已有话题
        result = await db.execute(select(Topic).order_by(Topic.post_count.desc()))
        existing_topics = result.scalars().all()

        # 3. 逐一比较相似度
        best_match: Optional[Topic] = None
        best_similarity = 0.0

        for topic in existing_topics:
            try:
                similarity = await self.check_similarity(
                    new_topic_name, new_summary,
                    topic.name, topic.summary,
                )
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = topic
            except Exception:
                continue

        # 4. 判断是否归入已有话题
        if best_match and best_similarity >= 80:
            return TopicMatchResult(
                topic_id=best_match.id,
                topic_name=best_match.name,
                summary=best_match.summary,
                is_new=False,
                similarity=best_similarity,
            )

        # 5. 创建新话题
        new_topic = Topic(
            name=new_topic_name,
            summary=new_summary,
            post_count=0,
        )
        db.add(new_topic)
        await db.flush()
        await db.refresh(new_topic)

        return TopicMatchResult(
            topic_id=new_topic.id,
            topic_name=new_topic.name,
            summary=new_topic.summary,
            is_new=True,
            similarity=0.0,
        )


# ==================== 快速匹配（基于关键词，不调用 AI） ====================

class FastTopicService:
    """
    快速话题匹配服务（不依赖 AI）

    使用关键词提取和字符串相似度进行快速匹配，
    适用于 AI 服务不可用或需要快速响应的场景。
    """

    @staticmethod
    def extract_keywords(text: str) -> set:
        """提取关键词（简单分词）"""
        # 移除标点符号
        text = re.sub(r'[^\w\s]', '', text)
        # 按空格分词
        words = set(text.split())
        # 过滤过短的词
        return {w for w in words if len(w) >= 2}

    @staticmethod
    def calculate_similarity(set_a: set, set_b: set) -> float:
        """计算两个关键词集合的 Jaccard 相似度"""
        if not set_a or not set_b:
            return 0.0
        intersection = len(set_a & set_b)
        union = len(set_a | set_b)
        return (intersection / union) * 100 if union > 0 else 0.0

    async def match_topic_fast(
        self,
        db: AsyncSession,
        complaint: str,
        category: str = "",
    ) -> Optional[Topic]:
        """
        快速匹配已有话题（不创建新话题）

        Returns:
            匹配到的 Topic 或 None
        """
        keywords = self.extract_keywords(complaint)
        if not keywords:
            return None

        result = await db.execute(select(Topic))
        existing_topics = result.scalars().all()

        best_match = None
        best_score = 0.0

        for topic in existing_topics:
            topic_keywords = self.extract_keywords(topic.name + " " + topic.summary)
            score = self.calculate_similarity(keywords, topic_keywords)
            if score > best_score:
                best_score = score
                best_match = topic

        if best_match and best_score >= 30:
            return best_match
        return None


# ==================== 工厂函数 ====================

def create_topic_service() -> TopicService:
    """创建话题服务实例"""
    return TopicService()


def create_fast_topic_service() -> FastTopicService:
    """创建快速话题服务实例"""
    return FastTopicService()
