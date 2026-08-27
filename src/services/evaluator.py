from __future__ import annotations

import json
from datetime import datetime

from config.settings import REPORT_DIR, SCORE_WEIGHTS
from src.models.schemas import AnswerRecord, EvaluationReport, ResumeProfile


def build_report(profile: ResumeProfile, records: list[AnswerRecord]) -> EvaluationReport:
    dimension_scores: dict[str, int] = {}
    for dim in SCORE_WEIGHTS:
        dim_scores = [
            record.dimension_scores.get(dim, record.score)
            for record in records
            if record.question.stage != "面试结束"
        ]
        if dim_scores:
            dimension_scores[dim] = round(sum(dim_scores) / len(dim_scores))
        else:
            dimension_scores[dim] = 0

    total = round(
        sum(dimension_scores[dim] * weight for dim, weight in SCORE_WEIGHTS.items())
        / sum(SCORE_WEIGHTS.values())
    )

    weaknesses = _weaknesses(dimension_scores)
    report = EvaluationReport(
        total_score=total,
        dimension_scores=dimension_scores,
        strengths=_strengths(profile, dimension_scores),
        weaknesses=weaknesses,
        action_items=_action_items(weaknesses),
        records=[record.model_dump() for record in records],
    )
    return report


def save_report(profile: ResumeProfile, report: EvaluationReport) -> str:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = REPORT_DIR / f"report_{profile.name}_{ts}.json"
    path.write_text(json.dumps(report.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def _strengths(profile: ResumeProfile, scores: dict[str, int]) -> list[str]:
    strengths = []
    if profile.skills:
        strengths.append(f"简历中体现了 {', '.join(profile.skills[:5])} 等技能基础。")
    if profile.projects:
        strengths.append(f"具备可追问的项目经历：{profile.projects[0].name}。")
    best_stage = max(scores, key=scores.get)
    if scores[best_stage] > 0:
        strengths.append(f"{best_stage} 表现相对最好，建议作为答辩亮点强化。")
    return strengths or ["已完成基本面试流程，具备进一步训练的数据基础。"]


def _weaknesses(scores: dict[str, int]) -> list[str]:
    items = []
    for stage, score in scores.items():
        if score and score < 70:
            items.append(f"{stage} 得分偏低，需要补齐核心知识点和表达结构。")
        if score == 0:
            items.append(f"{stage} 尚未完成足够题目，建议继续训练。")
    return items or ["整体表现较均衡，下一步重点提升回答深度和量化表达。"]


def _action_items(weaknesses: list[str]) -> list[str]:
    return [
        "每天复习 2 个高频八股主题，并用“定义-原理-场景-追问”四段式复述。",
        "为每个项目准备 STAR 版本介绍，补充个人贡献、技术难点和量化结果。",
        "整理 10 道错题，写出标准答案、易错点和自己的改进回答。",
        "用 60 秒版本和 3 分钟版本分别练习自我介绍与项目介绍。",
    ]
