from __future__ import annotations

import re
from dataclasses import dataclass

from config.settings import KNOWLEDGE_DIR
from src.models.schemas import InterviewQuestion
from src.utils.text_utils import keyword_hits, normalize_text


@dataclass
class KnowledgeChunk:
    title: str
    question: str
    answer: str
    tags: list[str]
    source: str


class RAGEngine:
    def __init__(self) -> None:
        self.chunks = self._load_knowledge()

    def retrieve(self, query: str, top_k: int = 3) -> list[KnowledgeChunk]:
        query_terms = set(re.findall(r"[\w\u4e00-\u9fa5]+", query.lower()))
        scored: list[tuple[int, KnowledgeChunk]] = []
        for chunk in self.chunks:
            text = f"{chunk.title} {chunk.question} {chunk.answer} {' '.join(chunk.tags)}".lower()
            score = sum(1 for term in query_terms if term and term in text)
            score += len(keyword_hits(text, chunk.tags))
            scored.append((score, chunk))
        ranked = [chunk for score, chunk in sorted(scored, key=lambda x: x[0], reverse=True) if score > 0]
        return ranked[:top_k] or self.chunks[:top_k]

    def generate_question(
        self,
        role: str,
        stage: str,
        resume_skills: list[str],
        excluded_questions: set[str] | None = None,
    ) -> InterviewQuestion:
        query = f"{role} {stage} {' '.join(resume_skills)}"
        excluded_questions = excluded_questions or set()
        candidates = self.retrieve(query, top_k=max(1, len(self.chunks)))
        chunk = next((item for item in candidates if item.question not in excluded_questions), None)
        if chunk is None:
            chunk = next((item for item in self.chunks if item.question not in excluded_questions), candidates[0])
        return InterviewQuestion(
            stage=stage,
            question=chunk.question,
            reference_answer=chunk.answer,
            knowledge_points=chunk.tags,
        )

    def score_answer(self, answer: str, reference_answer: str, knowledge_points: list[str]) -> tuple[int, str]:
        if not answer.strip():
            return 0, "回答为空，需要先给出基本概念、关键机制和应用场景。"

        answer_text = normalize_text(answer)
        ref_terms = set(re.findall(r"[\w\u4e00-\u9fa5]{2,}", reference_answer.lower()))
        hit_terms = [term for term in ref_terms if term in answer_text.lower()]
        kp_hits = keyword_hits(answer_text, knowledge_points)

        base = min(70, len(hit_terms) * 6)
        depth_bonus = 10 if any(word in answer_text for word in ["场景", "原因", "优点", "缺点", "取舍", "复杂度", "一致性"]) else 0
        structure_bonus = 10 if any(word in answer_text for word in ["首先", "其次", "最后", "第一", "第二"]) else 0
        kp_bonus = min(10, len(kp_hits) * 3)
        score = max(20, min(100, base + depth_bonus + structure_bonus + kp_bonus))

        if score >= 85:
            feedback = "回答较完整，核心点覆盖充分，可以继续补充边界场景和工程实践。"
        elif score >= 65:
            feedback = "回答覆盖了部分核心点，建议补充原理、典型场景和容易踩坑的位置。"
        else:
            feedback = "回答偏泛，需要先讲清定义，再说明关键机制、适用场景和常见追问。"
        return score, feedback

    def _load_knowledge(self) -> list[KnowledgeChunk]:
        chunks: list[KnowledgeChunk] = []
        for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            chunks.extend(self._parse_markdown(path.name, text))
        return chunks or [
            KnowledgeChunk(
                title="默认问题",
                question="请解释进程和线程的区别。",
                answer="进程是资源分配的基本单位，线程是 CPU 调度的基本单位；同一进程内线程共享地址空间和资源，但也需要处理同步和安全问题。",
                tags=["操作系统", "进程", "线程"],
                source="fallback",
            )
        ]

    def _parse_markdown(self, source: str, text: str) -> list[KnowledgeChunk]:
        blocks = re.split(r"\n(?=## )", text)
        chunks: list[KnowledgeChunk] = []
        for block in blocks:
            title_match = re.search(r"##\s*(.+)", block)
            q_match = re.search(r"问题[:：]\s*(.+)", block)
            a_match = re.search(r"参考答案[:：]\s*([\s\S]+?)(?:\n标签[:：]|\Z)", block)
            tag_match = re.search(r"标签[:：]\s*(.+)", block)
            if q_match and a_match:
                tags = [tag.strip() for tag in re.split(r"[,，/、]", tag_match.group(1))] if tag_match else []
                chunks.append(
                    KnowledgeChunk(
                        title=title_match.group(1).strip() if title_match else q_match.group(1).strip(),
                        question=q_match.group(1).strip(),
                        answer=normalize_text(a_match.group(1)),
                        tags=tags,
                        source=source,
                    )
                )
        return chunks
