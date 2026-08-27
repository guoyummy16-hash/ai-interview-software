from src.models.schemas import InterviewQuestion, Project


STAR_TEMPLATES = [
    ("Situation", "这个项目当时的业务背景是什么？为什么需要做这个系统？"),
    ("Task", "你在项目中具体负责哪一块？你的目标和交付物是什么？"),
    ("Action", "请讲一个你亲自解决的技术难点，包括方案选择和取舍。"),
    ("Result", "项目上线或完成后有哪些结果？有没有性能、用户、效率或成本方面的数据？"),
    ("Depth", "如果现在重新设计这个项目，你会优先优化哪一部分？为什么？"),
]


def generate_project_question(project: Project, index: int) -> InterviewQuestion:
    tag, question = STAR_TEMPLATES[index % len(STAR_TEMPLATES)]
    tech = "、".join(project.tech_stack[:4]) or "相关技术栈"
    return InterviewQuestion(
        stage="项目经历深挖",
        question=f"围绕「{project.name}」，{question}请结合 {tech} 说明。",
        reference_answer="优秀回答应包含项目背景、个人职责、具体行动、技术取舍、结果数据，以及对问题的复盘。",
        knowledge_points=["STAR", tag, "项目真实度", "技术深度"],
        project_name=project.name,
    )
