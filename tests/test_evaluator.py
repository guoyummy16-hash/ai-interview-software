from src.models.schemas import AnswerRecord, InterviewQuestion, ResumeProfile
from src.services.evaluator import build_report


def test_build_report() -> None:
    question = InterviewQuestion(stage="基础知识", question="测试问题", reference_answer="测试答案")
    record = AnswerRecord(question=question, answer="测试回答", score=80, feedback="ok")
    report = build_report(ResumeProfile(), [record])
    assert report.total_score >= 0
    assert "基础知识掌握程度" in report.dimension_scores
