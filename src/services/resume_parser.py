from __future__ import annotations

import json
import re
from pathlib import Path

from config.prompts import RESUME_EXTRACTION_PROMPT
from config.settings import PARSED_DIR, RESUME_DIR
from src.models.schemas import Education, Project, ResumeProfile
from src.services.llm_client import LLMClient
from src.utils.pdf_utils import extract_pdf_text
from src.utils.text_utils import first_non_empty_line, keyword_hits, normalize_text, split_sentences

SKILL_KEYWORDS = [
    "Python",
    "Java",
    "C++",
    "Go",
    "JavaScript",
    "TypeScript",
    "Vue",
    "React",
    "Spring Boot",
    "Django",
    "FastAPI",
    "MySQL",
    "PostgreSQL",
    "Redis",
    "MongoDB",
    "Linux",
    "Docker",
    "Kubernetes",
    "Git",
    "Nginx",
    "HTTP",
    "TCP",
    "操作系统",
    "计算机网络",
    "数据结构",
    "算法",
    "机器学习",
    "深度学习",
]

ROLE_KEYWORDS = {
    "AI应用开发": ["大模型", "RAG", "机器学习", "深度学习", "NLP", "向量数据库"],
    "算法工程师": ["算法", "机器学习", "深度学习", "推荐", "图像", "NLP"],
    "前端开发": ["Vue", "React", "TypeScript", "JavaScript", "前端"],
    "测试开发": ["测试", "自动化测试", "pytest", "selenium", "接口测试"],
    "后端开发": ["Java", "Spring Boot", "Python", "FastAPI", "MySQL", "Redis"],
}


def save_uploaded_resume(uploaded_file) -> Path:
    RESUME_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", uploaded_file.name)
    path = RESUME_DIR / safe_name
    path.write_bytes(uploaded_file.getbuffer())
    return path


def parse_resume(pdf_path: Path, llm: LLMClient | None = None) -> ResumeProfile:
    raw_text = extract_pdf_text(pdf_path)
    profile = _parse_with_llm(raw_text, llm or LLMClient())
    if profile is None:
        profile = _parse_with_rules(raw_text)

    PARSED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PARSED_DIR / f"{pdf_path.stem}.json"
    out_path.write_text(json.dumps(profile.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    return profile


def _parse_with_llm(raw_text: str, llm: LLMClient) -> ResumeProfile | None:
    if not llm.enabled:
        return None
    data = llm.json_chat(
        [
            {"role": "system", "content": RESUME_EXTRACTION_PROMPT},
            {"role": "user", "content": raw_text[:8000]},
        ]
    )
    if not data:
        return None
    try:
        profile = ResumeProfile.model_validate(data)
        return _clean_profile(profile, raw_text)
    except Exception:
        return None


def _clean_profile(profile: ResumeProfile, raw_text: str) -> ResumeProfile:
    text = normalize_text(raw_text)
    profile.name = profile.name.strip() or _guess_name(text)
    profile.target_role = profile.target_role if profile.target_role in ROLE_KEYWORDS else _infer_role(text)
    profile.skills = _dedupe([skill.strip() for skill in profile.skills if skill.strip()])
    if not profile.skills:
        profile.skills = keyword_hits(text, SKILL_KEYWORDS)
    profile.contact = {**_extract_contact(text), **{k: v for k, v in profile.contact.items() if v}}

    cleaned_projects = []
    invalid_prefixes = ("项目背景", "项目结果", "技术栈", "个人职责", "技术难点", "核心课程", "荣誉经历")
    for project in profile.projects:
        name = project.name.strip(" ：:")
        if not name or name.startswith(invalid_prefixes):
            continue
        project.name = name[:50]
        project.tech_stack = _dedupe([item for item in project.tech_stack if item]) or profile.skills[:6]
        project.description = project.description.strip()
        project.achievements = _dedupe([item for item in project.achievements if item.strip()])
        cleaned_projects.append(project)
    profile.projects = cleaned_projects or _extract_projects(text, profile.skills)

    if not profile.education:
        profile.education = _extract_education(text)
    profile.raw_text_preview = text[:1200]
    return profile


def _parse_with_rules(raw_text: str) -> ResumeProfile:
    text = normalize_text(raw_text)
    skills = keyword_hits(text, SKILL_KEYWORDS)
    target_role = _infer_role(text)
    projects = _extract_projects(text, skills)
    education = _extract_education(text)
    return ResumeProfile(
        name=_guess_name(text),
        target_role=target_role,
        contact=_extract_contact(text),
        skills=skills[:16],
        projects=projects,
        education=education,
        raw_text_preview=text[:1200],
    )


def _guess_name(text: str) -> str:
    for line in [item.strip() for item in text.splitlines() if item.strip()][:8]:
        if 1 < len(line) <= 12 and not any(token in line.lower() for token in ["email", "phone", "github", "求职", "电话", "邮箱"]):
            return line
    first_line = first_non_empty_line(text)
    if 1 < len(first_line) <= 12:
        return first_line
    return "候选人"


def _infer_role(text: str) -> str:
    scores = {
        role: len(keyword_hits(text, keywords))
        for role, keywords in ROLE_KEYWORDS.items()
    }
    return max(scores, key=scores.get) if scores else "后端开发"


def _extract_projects(text: str, skills: list[str]) -> list[Project]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    invalid_prefixes = ("项目背景", "项目结果", "技术栈", "个人职责", "技术难点", "核心课程", "荣誉经历")
    project_indexes = []
    for i, line in enumerate(lines):
        if line.startswith(invalid_prefixes):
            continue
        is_explicit_project_heading = re.match(r"^(项目经历|项目名称|项目[一二三四五六七八九十\d])", line)
        looks_like_short_title = (
            re.search(r"(系统|平台|助手|App|应用|管理)$", line)
            or re.search(r"(系统|平台|助手|App|应用|管理)[：:]", line)
        )
        is_sentence = line.endswith(("。", "；", ";")) or "，" in line
        if len(line) <= 60 and (is_explicit_project_heading or (looks_like_short_title and not is_sentence)):
            project_indexes.append(i)

    projects: list[Project] = []
    for idx in project_indexes[:3]:
        line = lines[idx]
        window_lines = []
        for next_line in lines[idx + 1 : idx + 8]:
            if next_line.startswith("项目经历") and window_lines:
                break
            if next_line in {"教育背景", "自我评价", "技能栈"}:
                break
            window_lines.append(next_line)
        window = "。".join(window_lines)
        projects.append(
            Project(
                name=line.strip(" ：:")[:50],
                role="核心开发/参与者",
                tech_stack=skills[:8],
                description=window[:300] or line,
                achievements=split_sentences(window, limit=3),
            )
        )
    if not projects:
        projects.append(
            Project(
                name="简历项目",
                role="项目参与者",
                tech_stack=skills[:6],
                description="请在面试中补充项目背景、技术方案和个人贡献。",
            )
        )
    return projects


def _extract_education(text: str) -> list[Education]:
    degree = ""
    for item in ["本科", "硕士", "博士", "大专"]:
        if item in text:
            degree = item
            break
    school_match = re.search(r"([\u4e00-\u9fa5A-Za-z]{2,30}(大学|学院|学校))", text)
    major_match = re.search(r"(计算机科学与技术|软件工程|网络工程|人工智能|数据科学|信息安全)", text)
    return [
        Education(
            school=school_match.group(1) if school_match else "",
            major=major_match.group(1) if major_match else "计算机相关专业",
            degree=degree,
            period="",
            highlights=[],
        )
    ]


def _extract_contact(text: str) -> dict[str, str]:
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    phone_match = re.search(r"1[3-9]\d{9}|1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}", text)
    github_match = re.search(r"github\.com/[A-Za-z0-9_.-]+", text, re.IGNORECASE)
    contact = {}
    if email_match:
        contact["email"] = email_match.group(0)
    if phone_match:
        contact["phone"] = phone_match.group(0)
    if github_match:
        contact["github"] = github_match.group(0)
    return contact


def _dedupe(items: list[str]) -> list[str]:
    result = []
    seen = set()
    for item in items:
        clean = item.strip()
        if clean and clean.lower() not in seen:
            result.append(clean)
            seen.add(clean.lower())
    return result
