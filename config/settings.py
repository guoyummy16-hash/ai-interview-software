from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
RESUME_DIR = DATA_DIR / "resumes"
PARSED_DIR = DATA_DIR / "parsed"
REPORT_DIR = DATA_DIR / "reports"
KNOWLEDGE_DIR = ROOT_DIR / "knowledge_base"

SUPPORTED_ROLES = [
    "后端开发",
    "前端开发",
    "算法工程师",
    "测试开发",
    "AI应用开发",
]

INTERVIEW_STAGES = [
    "基础知识",
    "RAG知识库考察",
    "项目经历深挖",
    "综合追问",
]

EVALUATION_DIMENSIONS = [
    "基础知识掌握程度",
    "项目理解深度",
    "回答逻辑性",
    "表达完整性",
    "岗位匹配度",
]

SCORE_WEIGHTS = {
    "基础知识掌握程度": 0.25,
    "项目理解深度": 0.25,
    "回答逻辑性": 0.20,
    "表达完整性": 0.15,
    "岗位匹配度": 0.15,
}
