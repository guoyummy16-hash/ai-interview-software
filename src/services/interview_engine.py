from __future__ import annotations

from config.settings import INTERVIEW_STAGES
from src.models.schemas import AnswerRecord, InterviewQuestion, Project, ResumeProfile
from src.services.ai_interviewer import AIInterviewer, InterviewDecision
from src.services.project_probe import generate_project_question
from src.services.rag_engine import RAGEngine


STAGE_PLAN = [
    ("基础知识", 2),
    ("RAG知识库考察", 3),
    ("项目经历深挖", 3),
    ("综合追问", 1),
]

TOTAL_MAIN_QUESTIONS = sum(count for _, count in STAGE_PLAN)
FOLLOW_UP_THRESHOLD = 70


class InterviewEngine:
    def __init__(self) -> None:
        self.rag = RAGEngine()
        self.ai_interviewer = AIInterviewer()

    def next_question(self, profile: ResumeProfile, role: str, history: list[AnswerRecord]) -> InterviewQuestion:
        main_question_count = self.main_question_count(history)
        if main_question_count >= TOTAL_MAIN_QUESTIONS:
            return self.terminal_question(profile)

        stage = self._stage_for_main_index(main_question_count)
        asked_questions = {
            record.question.question
            for record in history
            if not record.question.is_follow_up and not record.question.is_terminal
        }

        if stage == "项目经历深挖":
            project_index = main_question_count - self._stage_start_index("项目经历深挖")
            projects = profile.projects or [
                Project(
                    name="简历项目",
                    role="项目参与者",
                    tech_stack=profile.skills[:5],
                    description="候选人暂未提供明确项目，面试官会要求补充项目背景和个人贡献。",
                )
            ]
            project = projects[project_index % len(projects)]
            return generate_project_question(project, project_index)

        if stage == "综合追问":
            return InterviewQuestion(
                stage="综合追问",
                question="请用 1 分钟总结你最适合这个岗位的三个理由，并说明接下来一个月会如何补齐短板。",
                reference_answer="优秀回答应结合岗位要求、个人项目、基础知识和可执行学习计划。",
                knowledge_points=["岗位匹配", "表达能力", "自我认知"],
            )

        return self.rag.generate_question(
            role,
            stage,
            profile.skills,
            excluded_questions=asked_questions,
        )

    def next_after_answer(
        self,
        profile: ResumeProfile,
        role: str,
        history: list[AnswerRecord],
        last_record: AnswerRecord,
    ) -> InterviewQuestion:
        if last_record.question.is_terminal:
            return last_record.question

        if last_record.question.is_follow_up:
            return self.next_question(profile, role, history)

        is_final_main = self.main_question_count(history) >= TOTAL_MAIN_QUESTIONS
        if self.should_follow_up(last_record):
            return self.follow_up_question(last_record)
        if is_final_main:
            return self.terminal_question(profile)
        return self.next_question(profile, role, history)

    def terminal_question(self, profile: ResumeProfile) -> InterviewQuestion:
        return InterviewQuestion(
            stage="面试结束",
            question=(
                f"{profile.name}，本轮模拟面试到这里就结束了。我已经覆盖了基础知识、知识库考察、"
                "项目经历深挖和综合表达。你可以查看评估报告，重点关注低分维度和改进建议。"
            ),
            reference_answer="面试结束。",
            knowledge_points=["综合评估"],
            is_terminal=True,
        )

    def follow_up_question(self, record: AnswerRecord) -> InterviewQuestion:
        question = record.question
        ai_follow_up = getattr(record, "ai_follow_up_question", "")
        if ai_follow_up:
            return InterviewQuestion(
                stage=question.stage,
                question=ai_follow_up,
                reference_answer=question.reference_answer,
                knowledge_points=question.knowledge_points,
                project_name=question.project_name,
                is_follow_up=True,
            )

        answer = record.answer.strip()
        missing_hint = self._missing_hint(question.stage, answer)

        if question.stage == "项目经历深挖":
            follow_text = (
                f"追问：你刚才的回答里{missing_hint}。请继续围绕「{question.project_name or '这个项目'}」说明："
                "这部分是不是你亲自做的？当时有哪些替代方案，为什么最后选择这个方案？有没有量化结果？"
            )
        elif question.stage == "综合追问":
            follow_text = (
                f"追问：你刚才的总结里{missing_hint}。请补充一个具体例子，证明你和这个岗位是匹配的。"
            )
        else:
            points = "、".join(question.knowledge_points[:3]) or "核心知识点"
            follow_text = (
                f"追问：你刚才的回答里{missing_hint}。请围绕 {points} 再补充："
                "它的底层原理是什么？在真实项目中什么时候会用到？常见坑是什么？"
            )

        return InterviewQuestion(
            stage=question.stage,
            question=follow_text,
            reference_answer=question.reference_answer,
            knowledge_points=question.knowledge_points,
            project_name=question.project_name,
            is_follow_up=True,
        )

    def evaluate(
        self,
        profile: ResumeProfile,
        role: str,
        history: list[AnswerRecord],
        question: InterviewQuestion,
        answer: str,
    ) -> tuple[int, str, dict[str, int], InterviewDecision | None]:
        ai_decision = self.ai_interviewer.evaluate_answer(profile, role, history, question, answer)
        if ai_decision:
            dims = ai_decision.dimension_scores or {}
            return ai_decision.score, ai_decision.feedback, dims, ai_decision
        score, feedback, dims = self.score(question, answer)
        return score, feedback, dims, None

    def score(self, question: InterviewQuestion, answer: str) -> tuple[int, str, dict[str, int]]:
        if question.is_terminal:
            return 0, "面试已经结束。", {}
        if question.stage == "项目经历深挖":
            return self._score_project_answer(answer)
        score, feedback = self.rag.score_answer(answer, question.reference_answer, question.knowledge_points)
        dims = self._fallback_dimension_scores(question.stage, answer, score)
        return score, feedback, dims

    def should_follow_up(self, record: AnswerRecord) -> bool:
        if record.question.is_follow_up or record.question.is_terminal:
            return False
        ai_should_follow_up = getattr(record, "ai_should_follow_up", None)
        if ai_should_follow_up is not None:
            return bool(ai_should_follow_up)
        answer = record.answer.strip()
        if not answer:
            return True
        missing_hint = self._missing_hint(record.question.stage, answer)
        if missing_hint.startswith("整体不错"):
            return False
        if missing_hint.startswith("缺少") or "还没有" in missing_hint:
            return True
        return record.score < FOLLOW_UP_THRESHOLD

    def main_question_count(self, history: list[AnswerRecord]) -> int:
        return len(
            [
                record
                for record in history
                if not record.question.is_follow_up and not record.question.is_terminal
            ]
        )

    def _stage_for_main_index(self, index: int) -> str:
        cursor = 0
        for stage, count in STAGE_PLAN:
            if cursor <= index < cursor + count:
                return stage
            cursor += count
        return "面试结束"

    def _stage_start_index(self, target_stage: str) -> int:
        cursor = 0
        for stage, count in STAGE_PLAN:
            if stage == target_stage:
                return cursor
            cursor += count
        return cursor

    def _score_project_answer(self, answer: str) -> tuple[int, str, dict[str, int]]:
        if not answer.strip():
            return 0, "项目回答为空，需要补充背景、职责、行动和结果。", {}
        score = 35
        checks = {
            "背景": ["背景", "需求", "业务", "场景"],
            "职责": ["负责", "我", "个人", "模块"],
            "行动": ["实现", "设计", "优化", "排查", "解决"],
            "结果": ["提升", "降低", "上线", "用户", "%", "ms", "QPS"],
            "取舍": ["取舍", "原因", "方案", "对比", "瓶颈"],
        }
        missing = []
        for name, keywords in checks.items():
            if any(word in answer for word in keywords):
                score += 12
            else:
                missing.append(name)
        score = min(100, score)
        if score < 80:
            feedback = f"项目回答还可以继续补充：{'、'.join(missing[:3])}。建议说清个人贡献、方案取舍和量化结果。"
        else:
            feedback = "项目回答较扎实，已经体现个人贡献和技术深度。"
        dims = self._fallback_dimension_scores("项目经历深挖", answer, score)
        return score, feedback, dims

    def _fallback_dimension_scores(self, stage: str, answer: str, score: int) -> dict[str, int]:
        dims: dict[str, int] = {}
        if stage == "项目经历深挖":
            dims["项目理解深度"] = score
            dims["基础知识掌握程度"] = max(0, score - 15)
        else:
            dims["基础知识掌握程度"] = score
            dims["项目理解深度"] = max(0, score - 20)
        logic_keywords = ["首先", "其次", "最后", "第一", "第二", "因为", "所以", "另外"]
        dims["回答逻辑性"] = min(100, score + 15) if any(w in answer for w in logic_keywords) else max(0, score - 10)
        if len(answer) > 100:
            dims["表达完整性"] = min(100, score + 5)
        elif len(answer) > 30:
            dims["表达完整性"] = score
        else:
            dims["表达完整性"] = max(0, score - 20)
        dims["岗位匹配度"] = score
        return dims

    def _missing_hint(self, stage: str, answer: str) -> str:
        if not answer:
            return "还没有给出有效信息"
        if stage == "项目经历深挖":
            checks = [
                ("项目背景", ["背景", "需求", "业务", "场景"]),
                ("个人职责", ["负责", "我", "个人", "模块"]),
                ("技术行动", ["实现", "设计", "优化", "排查", "解决"]),
                ("量化结果", ["提升", "降低", "上线", "用户", "%", "ms", "QPS"]),
                ("方案取舍", ["取舍", "原因", "方案", "对比", "瓶颈"]),
            ]
        else:
            checks = [
                ("概念定义", ["是", "指", "概念", "定义"]),
                ("底层原理", ["原理", "机制", "过程", "实现"]),
                ("应用场景", ["场景", "使用", "适合", "项目"]),
                ("优缺点或风险", ["优点", "缺点", "风险", "问题", "坑"]),
            ]

        missing = [name for name, words in checks if not any(word in answer for word in words)]
        if not missing:
            return "整体不错，但还可以继续挖深"
        return "缺少" + "、".join(missing[:2])


def stage_progress(history: list[AnswerRecord]) -> dict[str, int]:
    progress = {stage: 0 for stage in INTERVIEW_STAGES}
    progress["面试结束"] = 0
    for record in history:
        progress[record.question.stage] = progress.get(record.question.stage, 0) + 1
    return progress
