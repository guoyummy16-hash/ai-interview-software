from __future__ import annotations

from pydantic import BaseModel, Field, ValidationError

from src.models.schemas import AnswerRecord, InterviewQuestion, ResumeProfile
from src.services.llm_client import LLMClient


class InterviewDecision(BaseModel):
    score: int = Field(ge=0, le=100)
    feedback: str
    should_follow_up: bool
    follow_up_question: str = ""
    dimension_scores: dict[str, int] = Field(default_factory=dict)


class AIInterviewer:
    def __init__(self, llm: LLMClient | None = None) -> None:
        self.llm = llm or LLMClient()

    @property
    def enabled(self) -> bool:
        return self.llm.enabled

    def evaluate_answer(
        self,
        profile: ResumeProfile,
        role: str,
        history: list[AnswerRecord],
        question: InterviewQuestion,
        answer: str,
    ) -> InterviewDecision | None:
        if not self.enabled or question.is_terminal:
            return None

        history_text = self._history_summary(history)
        prompt = f"""
你是一名严谨但友好的计算机校招 AI 面试官，正在面试候选人。

候选人姓名：{profile.name}
目标岗位：{role}
候选人技能：{"、".join(profile.skills[:12]) or "未知"}
当前阶段：{question.stage}
当前问题：{question.question}
参考答案/考察要点：{question.reference_answer}
知识点：{"、".join(question.knowledge_points)}
项目名：{question.project_name or "无"}
历史面试摘要：
{history_text}

候选人回答：
{answer}

请完成五件事：
1. 按以下五个维度分别打 0-100 分：
   - 基础知识掌握程度：对计算机基础概念和原理的掌握
   - 项目理解深度：对项目技术细节、架构、难点的理解程度（如果当前问题与项目无关，根据回答体现的技术深度评分）
   - 回答逻辑性：思路是否清晰、是否结构化表达
   - 表达完整性：是否完整覆盖要点、是否有遗漏
   - 岗位匹配度：回答是否体现与{role}岗位相关的技术和能力
2. 给出总分（0-100），作为五维度的综合加权。
3. 给出简短反馈，指出答得好的点和缺失点。
4. 判断是否需要追问。只有回答明显缺少关键原理、项目细节、个人贡献、方案取舍或量化结果时才追问。
5. 如果需要追问，生成一句自然、具体、贴合回答内容的追问；如果不需要追问，follow_up_question 为空字符串。

只输出 JSON，不要输出 Markdown，不要解释。格式：
{{
  "score": 76,
  "dimension_scores": {{
    "基础知识掌握程度": 80,
    "项目理解深度": 70,
    "回答逻辑性": 75,
    "表达完整性": 65,
    "岗位匹配度": 78
  }},
  "feedback": "回答覆盖了基本概念，但缺少底层原理和真实项目场景。",
  "should_follow_up": true,
  "follow_up_question": "你刚才提到 Redis 缓存空值，如果后续数据真的创建了，你怎么保证缓存一致性？"
}}
"""
        data = self.llm.json_chat(
            [
                {
                    "role": "system",
                    "content": "你是计算机校招 AI 面试官。必须严格输出合法 JSON。",
                },
                {"role": "user", "content": prompt},
            ]
        )
        if not data:
            return None
        try:
            decision = InterviewDecision.model_validate(data)
        except ValidationError:
            return None
        decision.score = max(0, min(100, decision.score))
        if not decision.should_follow_up:
            decision.follow_up_question = ""
        return decision

    def _history_summary(self, history: list[AnswerRecord]) -> str:
        if not history:
            return "暂无历史记录。"
        recent = history[-6:]
        lines = []
        for index, record in enumerate(recent, 1):
            q_type = "追问" if record.question.is_follow_up else "主问题"
            lines.append(
                f"{index}. [{record.question.stage}/{q_type}] 问：{record.question.question[:80]} "
                f"答：{record.answer[:100]} 得分：{record.score}"
            )
        return "\n".join(lines)
