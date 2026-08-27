from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Education(BaseModel):
    school: str = ""
    major: str = ""
    degree: str = ""
    period: str = ""
    highlights: list[str] = Field(default_factory=list)


class Project(BaseModel):
    name: str = ""
    role: str = ""
    tech_stack: list[str] = Field(default_factory=list)
    description: str = ""
    achievements: list[str] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    name: str = "候选人"
    target_role: str = "后端开发"
    contact: dict[str, str] = Field(default_factory=dict)
    skills: list[str] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    raw_text_preview: str = ""


class InterviewQuestion(BaseModel):
    stage: str
    question: str
    reference_answer: str = ""
    knowledge_points: list[str] = Field(default_factory=list)
    project_name: str = ""
    is_follow_up: bool = False
    is_terminal: bool = False


class AnswerRecord(BaseModel):
    question: InterviewQuestion
    answer: str
    score: int
    feedback: str
    dimension_scores: dict[str, int] = Field(default_factory=dict)
    ai_should_follow_up: bool | None = None
    ai_follow_up_question: str = ""


class EvaluationReport(BaseModel):
    total_score: int
    dimension_scores: dict[str, int]
    strengths: list[str]
    weaknesses: list[str]
    action_items: list[str]
    records: list[dict[str, Any]]
