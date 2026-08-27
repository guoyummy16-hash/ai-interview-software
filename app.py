from __future__ import annotations

import base64
import html
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from config.settings import SUPPORTED_ROLES
from src.models.schemas import AnswerRecord, ResumeProfile
from src.services.evaluator import build_report, save_report
from src.services.interview_engine import InterviewEngine, stage_progress
from src.services.llm_client import LLMClient
from src.services.resume_parser import parse_resume, save_uploaded_resume
from src.services.tts_service import available_voice_names, synthesize_to_data_uri, synthesize_to_file


ROOT_DIR = Path(__file__).resolve().parent
AVATAR_PATH = ROOT_DIR / "assets" / "ai_interviewer.jpg"
VOICE_OPTION_LABELS = {
    "专业面试官": "专业面试官",
}


st.set_page_config(
    page_title="AI模拟面试与能力提升软件",
    layout="wide",
)


def inject_global_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --bg-deep: #060a14;
            --bg-main: #0a0f1a;
            --bg-panel: #101728;
            --bg-panel-2: #16203a;
            --bg-glass: rgba(16, 23, 40, 0.72);
            --line-soft: rgba(100, 130, 180, 0.18);
            --line-glow: rgba(74, 158, 255, 0.35);
            --text-main: #e8f0fc;
            --text-muted: #8295b0;
            --blue: #4a9eff;
            --blue-deep: #1a5fbf;
            --teal: #38d4b6;
            --teal-glow: rgba(56, 212, 182, 0.6);
            --coral: #ff6b6b;
            --amber: #f5b942;
            --grad-blue: linear-gradient(135deg, #4a9eff, #38d4b6);
        }

        .stApp {
            background:
                radial-gradient(ellipse 80% 50% at 50% 0%, rgba(26, 95, 191, 0.10), transparent),
                radial-gradient(ellipse 60% 40% at 80% 80%, rgba(56, 212, 182, 0.05), transparent),
                linear-gradient(180deg, var(--bg-main), var(--bg-deep));
            color: var(--text-main);
            font-family: 'Inter', 'Microsoft YaHei', sans-serif;
        }

        .block-container {
            max-width: 1320px;
            padding-top: 1.2rem;
            padding-bottom: 3rem;
        }

        h1 {
            background: linear-gradient(135deg, #ffffff 0%, #4a9eff 50%, #38d4b6 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            font-weight: 700;
            font-size: 2.2rem;
            letter-spacing: -0.5px;
            padding-bottom: 0.1rem;
        }

        h2, h3 {
            color: #f1f6ff;
            font-weight: 600;
            letter-spacing: -0.2px;
        }

        .stMarkdown strong {
            color: #4a9eff;
        }

        [data-testid="stCaptionContainer"], .stCaption, p {
            color: var(--text-muted);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #060a14, #080d18);
            border-right: 1px solid var(--line-soft);
        }

        [data-testid="stSidebar"] * {
            color: #c5d3e8;
        }

        [data-testid="stSidebar"] .stMarkdown h1,
        [data-testid="stSidebar"] .stMarkdown h2,
        [data-testid="stSidebar"] .stMarkdown h3 {
            color: #4a9eff;
        }

        .stTabs > div > div > button {
            color: var(--text-muted);
            border-radius: 10px 10px 0 0;
            border-bottom: 2px solid transparent;
            font-weight: 500;
            font-size: 15px;
            padding: 8px 20px;
            transition: all 0.2s ease;
        }

        .stTabs > div > div > button:hover {
            color: #c5d3e8;
            background: rgba(74, 158, 255, 0.06);
        }

        .stTabs > div > div > button[aria-selected="true"] {
            color: #ffffff;
            border-bottom-color: var(--blue);
            background: rgba(74, 158, 255, 0.08);
        }

        [data-testid="stMetric"] {
            background: var(--bg-glass);
            backdrop-filter: blur(12px);
            border: 1px solid var(--line-soft);
            border-radius: 12px;
            padding: 16px 18px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.2);
            transition: border-color 0.2s ease;
        }

        [data-testid="stMetric"]:hover {
            border-color: var(--line-glow);
        }

        [data-testid="stMetric"] label,
        [data-testid="stMetric"] [data-testid="stMetricValue"] {
            color: #f3f8ff;
        }

        .stAlert {
            border-radius: 10px;
            border: 1px solid var(--line-soft);
            backdrop-filter: blur(8px);
        }

        .stInfo {
            background: rgba(26, 95, 191, 0.15);
            border-color: rgba(74, 158, 255, 0.30);
            color: #c5d3e8;
        }

        .stSuccess {
            background: rgba(20, 100, 80, 0.18);
            border-color: rgba(56, 212, 182, 0.28);
            color: #c5d3e8;
        }

        .stWarning {
            background: rgba(130, 80, 25, 0.18);
            border-color: rgba(245, 185, 66, 0.28);
            color: #c5d3e8;
        }

        .stButton > button,
        [data-testid="stFileUploader"] button {
            border-radius: 10px;
            border: 1px solid rgba(74, 158, 255, 0.25);
            background: var(--bg-panel);
            color: #e8f0fc;
            font-weight: 500;
            transition: all 0.2s ease;
            box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        }

        .stButton > button:hover,
        [data-testid="stFileUploader"] button:hover {
            transform: translateY(-1px);
            border-color: var(--teal-glow);
            background: var(--bg-panel-2);
            color: #ffffff;
            box-shadow: 0 4px 16px rgba(56, 212, 182, 0.15);
        }

        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, var(--blue-deep), var(--blue));
            border-color: var(--blue);
            color: #ffffff;
            font-weight: 600;
            box-shadow: 0 4px 16px rgba(74, 158, 255, 0.3);
        }

        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #2070df, #5aa8ff);
            box-shadow: 0 6px 24px rgba(74, 158, 255, 0.4);
        }

        .stTextArea textarea,
        [data-baseweb="select"] > div,
        [data-testid="stFileUploader"] {
            border-radius: 10px;
            background: rgba(16, 23, 40, 0.6);
            border-color: var(--line-soft);
            color: #f8fbff;
            backdrop-filter: blur(8px);
        }

        .stTextArea textarea:focus {
            border-color: var(--blue);
            box-shadow: 0 0 0 2px rgba(74, 158, 255, 0.2);
        }

        details {
            border-radius: 10px !important;
            background: var(--bg-glass) !important;
            border: 1px solid var(--line-soft) !important;
            backdrop-filter: blur(8px);
        }

        .ai-topline {
            display: flex;
            align-items: center;
            gap: 10px;
            margin: 4px 0 12px 0;
            color: var(--text-muted);
            font-size: 14px;
        }

        .ai-dot {
            width: 8px;
            height: 8px;
            border-radius: 999px;
            background: var(--teal);
            box-shadow: 0 0 12px var(--teal-glow);
            animation: pulse 2s ease-in-out infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; box-shadow: 0 0 12px var(--teal-glow); }
            50% { opacity: 0.7; box-shadow: 0 0 20px var(--teal-glow); }
        }

        .ai-panel {
            border: 1px solid var(--line-soft);
            border-radius: 12px;
            background: var(--bg-glass);
            backdrop-filter: blur(12px);
            padding: 18px 20px;
            margin: 8px 0 18px 0;
            box-shadow: 0 8px 32px rgba(0,0,0,0.2);
        }

        .ai-question {
            color: #dbeafe;
            background: linear-gradient(135deg, rgba(23, 35, 56, 0.8), rgba(16, 23, 40, 0.8));
            border-left: 3px solid var(--blue);
            border-radius: 10px;
            padding: 16px 20px;
            font-size: 17px;
            line-height: 1.7;
            box-shadow: 0 4px 16px rgba(0,0,0,0.15);
        }

        .chip-row {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            margin: 10px 0 8px 0;
        }

        .chip {
            display: inline-flex;
            align-items: center;
            min-height: 28px;
            padding: 3px 12px;
            border-radius: 999px;
            border: 1px solid rgba(74, 158, 255, 0.2);
            color: #a8c5e8;
            background: rgba(16, 23, 40, 0.6);
            font-size: 13px;
            font-weight: 500;
            backdrop-filter: blur(8px);
            transition: all 0.2s ease;
        }

        .chip:hover {
            border-color: var(--teal-glow);
            color: #c5d3e8;
        }

        .hero-badge {
            display: inline-block;
            padding: 4px 14px;
            border-radius: 999px;
            background: linear-gradient(135deg, rgba(74, 158, 255, 0.12), rgba(56, 212, 182, 0.08));
            border: 1px solid rgba(74, 158, 255, 0.25);
            color: #a8c5e8;
            font-size: 13px;
            margin-bottom: 6px;
        }

        .stDivider {
            border-top: 1px solid var(--line-soft);
        }

        [data-testid="stHorizontalBlock"] {
            gap: 0.6rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state() -> None:
    defaults = {
        "profile": None,
        "current_question": None,
        "records": [],
        "report": None,
        "report_path": "",
        "role": SUPPORTED_ROLES[0],
        "voice_mode": False,
        "voice_style": "专业面试官",
        "last_spoken_question": "",
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def play_audio_once(text: str, key: str, voice_name: str) -> None:
    audio_uri = synthesize_to_data_uri(text, voice_name)
    if not audio_uri:
        fallback_browser_tts(text, key)
        return
    components.html(
        f"""
        <script>
        const marker = "audio_" + {key!r};
        const src = {audio_uri!r};
        if (window.parent.sessionStorage.getItem(marker) !== src) {{
            window.parent.sessionStorage.setItem(marker, src);
            const audio = new Audio(src);
            audio.autoplay = true;
            audio.play().catch(() => {{}});
        }}
        </script>
        """,
        height=0,
    )


def fallback_browser_tts(text: str, key: str) -> None:
    safe_text = text.replace("\\", "\\\\").replace("`", "\\`").replace("$", "\\$")
    components.html(
        f"""
        <script>
        const text = `{safe_text}`;
        const marker = "fallback_spoken_" + {key!r};
        if (window.parent.sessionStorage.getItem(marker) !== text) {{
            window.parent.sessionStorage.setItem(marker, text);
            const synth = window.parent.speechSynthesis;
            if (synth) {{
                synth.cancel();
                const utterance = new SpeechSynthesisUtterance(text);
                utterance.lang = "zh-CN";
                utterance.rate = 0.92;
                utterance.pitch = 0.9;
                synth.speak(utterance);
            }}
        }}
        </script>
        """,
        height=0,
    )


def render_interviewer_audio(text: str, key: str, voice_name: str) -> None:
    from src.services.tts_service import synthesize_to_file
    audio_path = synthesize_to_file(text, voice_name)
    audio_uri = synthesize_to_data_uri(text, voice_name)
    safe_id = "".join(ch if ch.isalnum() else "_" for ch in key)
    display_voice = html.escape(VOICE_OPTION_LABELS.get(voice_name, voice_name))

    if audio_uri and audio_path and audio_path.exists():
        components.html(
            f"""
            <style>
            .voice-console {{
                box-sizing: border-box;
                width: 100%;
                margin: 12px 0 8px;
                padding: 14px 16px;
                border: 1px solid rgba(116, 143, 185, 0.28);
                border-radius: 8px;
                background: linear-gradient(135deg, rgba(18, 25, 38, 0.98), rgba(12, 17, 28, 0.98));
                color: #e7eefc;
                font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
                box-shadow: 0 16px 40px rgba(0, 0, 0, 0.22);
            }}
            .voice-head {{
                display: flex;
                align-items: center;
                gap: 10px;
                margin-bottom: 12px;
                color: #9fb0c8;
                font-size: 14px;
            }}
            .voice-dot {{
                width: 8px;
                height: 8px;
                border-radius: 50%;
                background: #72dbc7;
                box-shadow: 0 0 0 5px rgba(114, 219, 199, 0.12);
            }}
            .voice-tag {{
                margin-left: auto;
                padding: 4px 10px;
                border-radius: 999px;
                background: rgba(106, 167, 255, 0.12);
                color: #bcd5ff;
                font-size: 12px;
            }}
            .voice-row {{
                display: flex;
                align-items: center;
                gap: 12px;
            }}
            .voice-replay {{
                min-width: 108px;
                border: 0;
                border-radius: 6px;
                padding: 8px 12px;
                background: rgba(106, 167, 255, 0.14);
                color: #cfe0ff;
                font-weight: 700;
                cursor: pointer;
            }}
            .voice-replay:hover {{
                background: rgba(106, 167, 255, 0.24);
            }}
            .voice-status {{
                color: #c6d2e4;
                font-size: 14px;
                line-height: 1.5;
            }}
            </style>
            <div class="voice-console">
                <div class="voice-head">
                    <span class="voice-dot"></span>
                    <span>面试官语音</span>
                    <span class="voice-tag">{display_voice}</span>
                </div>
                <div class="voice-row">
                    <span class="voice-status" id="status_{safe_id}">面试官正在准备开口...</span>
                    <button class="voice-replay" id="play_{safe_id}">重复上次提问</button>
                </div>
                <audio id="audio_{safe_id}" src="{audio_uri}" preload="auto"></audio>
            </div>
            <div style="text-align:center;color:#6b7a90;font-size:12px;margin:4px 0 8px;">没听清提问，点此重复上一次提问</div>
            <script>
            const marker_{safe_id} = "audio_" + {key!r};
            const src_{safe_id} = {audio_uri!r};
            const audio_{safe_id} = document.getElementById("audio_{safe_id}");
            const play_{safe_id} = document.getElementById("play_{safe_id}");
            const status_{safe_id} = document.getElementById("status_{safe_id}");

            function playInterviewer_{safe_id}() {{
                audio_{safe_id}.currentTime = 0;
                audio_{safe_id}.play()
                    .then(() => {{ status_{safe_id}.textContent = "面试官正在朗读，请听题后作答。"; }})
                    .catch(() => {{ status_{safe_id}.textContent = "浏览器拦截了自动播放，请点击上方播放器或重新朗读。"; }});
            }}
            play_{safe_id}.addEventListener("click", () => {{
                playInterviewer_{safe_id}();
            }});
            audio_{safe_id}.addEventListener("ended", () => {{
                status_{safe_id}.textContent = "朗读结束，请在下方文本框输入回答。";
            }});
            if (window.parent.sessionStorage.getItem(marker_{safe_id}) !== src_{safe_id}) {{
                window.parent.sessionStorage.setItem(marker_{safe_id}, src_{safe_id});
                playInterviewer_{safe_id}();
            }}
            </script>
            """,
            height=118,
        )
        return

    st.info("当前没有生成本地音频，已切换为浏览器朗读。若浏览器拦截自动播放，请继续使用文字题面。")
    fallback_browser_tts(text, key)


@st.cache_data
def avatar_data_uri() -> str:
    if not AVATAR_PATH.exists():
        return ""
    encoded = base64.b64encode(AVATAR_PATH.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def render_avatar_card(is_speaking: bool, stage: str, badge: str) -> None:
    image_uri = avatar_data_uri()
    speaking_class = " speaking" if is_speaking else ""
    status = "正在语音面试" if is_speaking else "面试官待命"
    image_html = (
        f'<img class="avatar-img" src="{image_uri}" alt="AI interviewer" />'
        if image_uri
        else '<div class="avatar-placeholder">AI</div>'
    )
    components.html(
        f"""
        <style>
        .avatar-wrap {{
            width: 100%;
            max-width: 260px;
            margin: 0 auto 12px auto;
            padding: 14px;
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 8px;
            background: linear-gradient(180deg, rgba(20, 28, 42, 0.96), rgba(12, 18, 28, 0.96));
            box-shadow: 0 14px 36px rgba(0, 0, 0, 0.34);
            font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
        }}
        .avatar-stage {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            color: #e6eef8;
            font-size: 13px;
            font-weight: 700;
        }}
        .avatar-badge {{
            padding: 3px 8px;
            border-radius: 999px;
            background: rgba(106, 167, 255, 0.16);
            color: #9bc6ff;
            font-size: 12px;
        }}
        .avatar-frame {{
            position: relative;
            width: 210px;
            height: 210px;
            margin: 0 auto;
            border-radius: 8px;
            overflow: hidden;
            background: #101827;
            animation: floatAvatar 3.4s ease-in-out infinite;
        }}
        .avatar-frame.speaking {{
            box-shadow: 0 0 0 4px rgba(68, 210, 184, 0.10), 0 0 32px rgba(106, 167, 255, 0.26);
        }}
        .avatar-img {{
            width: 100%;
            height: 100%;
            object-fit: cover;
            transform: scale(1.08);
        }}
        .avatar-placeholder {{
            width: 100%;
            height: 100%;
            display: grid;
            place-items: center;
            color: #2554a4;
            font-size: 48px;
            font-weight: 800;
        }}
        .avatar-ring {{
            position: absolute;
            inset: 12px;
            border: 2px solid rgba(58, 134, 255, 0.0);
            border-radius: 8px;
        }}
        .avatar-frame.speaking .avatar-ring {{
            animation: pulseRing 1.2s ease-out infinite;
            border-color: rgba(68, 210, 184, 0.62);
        }}
        .sound-bars {{
            display: flex;
            gap: 4px;
            justify-content: center;
            align-items: end;
            height: 26px;
            margin-top: 12px;
        }}
        .sound-bars span {{
            width: 5px;
            height: 8px;
            border-radius: 999px;
            background: #44d2b8;
            opacity: 0.35;
        }}
        .speaking + .sound-bars span {{
            animation: equalize 0.8s ease-in-out infinite;
            opacity: 0.85;
        }}
        .speaking + .sound-bars span:nth-child(2) {{ animation-delay: 0.12s; }}
        .speaking + .sound-bars span:nth-child(3) {{ animation-delay: 0.24s; }}
        .speaking + .sound-bars span:nth-child(4) {{ animation-delay: 0.36s; }}
        .avatar-status {{
            text-align: center;
            color: #9aa9bd;
            font-size: 13px;
            margin-top: 8px;
        }}
        @keyframes floatAvatar {{
            0%, 100% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-7px); }}
        }}
        @keyframes pulseRing {{
            0% {{ transform: scale(0.95); opacity: 0.85; }}
            100% {{ transform: scale(1.08); opacity: 0; }}
        }}
        @keyframes equalize {{
            0%, 100% {{ height: 8px; }}
            50% {{ height: 24px; }}
        }}
        </style>
        <div class="avatar-wrap">
            <div class="avatar-stage">
                <span>{html.escape(stage)}</span>
                <span class="avatar-badge">{html.escape(badge)}</span>
            </div>
            <div class="avatar-frame{speaking_class}">
                {image_html}
                <div class="avatar-ring"></div>
            </div>
            <div class="sound-bars">
                <span></span><span></span><span></span><span></span>
            </div>
            <div class="avatar-status">{status}</div>
        </div>
        """,
        height=330,
    )


def profile_to_dict(profile: ResumeProfile) -> dict:
    return profile.model_dump()


def render_profile(profile: ResumeProfile) -> None:
    st.markdown("### 简历解析结果")
    c1, c2, c3 = st.columns(3)
    c1.metric("候选人", profile.name)
    c2.metric("推断方向", profile.target_role)
    c3.metric("项目数量", len(profile.projects))

    st.markdown("**技能栈**")
    if profile.skills:
        st.write(" ".join([f"`{skill}`" for skill in profile.skills]))
    else:
        st.info("暂未识别到明确技能，可在简历中补充技术关键词。")

    st.markdown("**项目经历**")
    for project in profile.projects:
        with st.expander(project.name or "项目经历", expanded=True):
            st.write(project.description)
            if project.tech_stack:
                st.caption("技术栈：" + "、".join(project.tech_stack))

    with st.expander("结构化 JSON"):
        st.json(profile_to_dict(profile))


def render_radar(dimension_scores: dict[str, int]) -> None:
    labels = list(dimension_scores.keys())
    values = list(dimension_scores.values())
    fig = go.Figure(
        data=[
            go.Scatterpolar(
                r=values + values[:1],
                theta=labels + labels[:1],
                fill="toself",
                name="能力评分",
            )
        ]
    )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        height=360,
        margin=dict(l=20, r=20, t=20, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)


def submit_answer(
    engine: InterviewEngine,
    profile: ResumeProfile,
    role: str,
    question,
    answer: str,
) -> None:
    score, feedback, dim_scores, ai_decision = engine.evaluate(
        profile,
        role,
        st.session_state.records,
        question,
        answer,
    )
    record = AnswerRecord(
        question=question,
        answer=answer,
        score=score,
        feedback=feedback,
        dimension_scores=dim_scores,
        ai_should_follow_up=ai_decision.should_follow_up if ai_decision else None,
        ai_follow_up_question=ai_decision.follow_up_question if ai_decision else "",
    )
    st.session_state.records.append(record)
    st.session_state.current_question = engine.next_after_answer(
        profile,
        role,
        st.session_state.records,
        record,
    )


def render_interview(engine: InterviewEngine, profile: ResumeProfile) -> None:
    st.markdown("### 模拟面试")

    previous_role = st.session_state.role
    role = st.selectbox(
        "面试岗位",
        SUPPORTED_ROLES,
        index=SUPPORTED_ROLES.index(st.session_state.role)
        if st.session_state.role in SUPPORTED_ROLES
        else 0,
    )
    st.session_state.role = role
    if role != previous_role:
        st.session_state.current_question = None
        st.session_state.records = []
        st.session_state.report = None
        st.session_state.report_path = ""

    progress = stage_progress(st.session_state.records)
    progress_text = " | ".join([f"{stage} {count}题" for stage, count in progress.items()])
    st.caption(progress_text)

    voice_col, _ = st.columns([1.2, 3.8])
    st.session_state.voice_mode = voice_col.toggle(
        "语音面试模式",
        value=st.session_state.voice_mode,
        help="开启后，AI面试官会语音朗读问题。",
    )
    voice_names = available_voice_names()
    st.session_state.voice_style = st.selectbox(
        "面试官音色",
        voice_names,
        index=voice_names.index(st.session_state.voice_style)
        if st.session_state.voice_style in voice_names
        else 0,
        format_func=lambda name: VOICE_OPTION_LABELS.get(name, name),
        help="默认使用免费的微软 Edge TTS 专业男声。",
    )

    if st.session_state.current_question is None:
        st.session_state.current_question = engine.next_question(
            profile,
            role,
            st.session_state.records,
        )

    end_col, _ = st.columns([1.2, 3])
    if end_col.button("结束面试并生成报告"):
        report = build_report(profile, st.session_state.records)
        st.session_state.report = report
        st.session_state.report_path = save_report(profile, report)

    question = st.session_state.current_question
    if question.is_terminal:
        st.success(f"面试官：{question.question}")
        if st.session_state.report is None:
            report = build_report(profile, st.session_state.records)
            st.session_state.report = report
            st.session_state.report_path = save_report(profile, report)
        st.info("本轮面试已自动结束，评估报告已生成。请切换到「评估报告」查看。")
        return

    badge = "追问" if question.is_follow_up else "主问题"
    intro_text = ""
    if not st.session_state.records and not question.is_follow_up:
        intro_text = (
            f"你好，{profile.name}。我会结合你的简历和{role}岗位要求进行模拟面试。"
            "我们先从第一道问题开始。"
        )
        st.success(f"面试官：{intro_text}")

    avatar_col, qa_col = st.columns([0.9, 2.1])
    with avatar_col:
        render_avatar_card(st.session_state.voice_mode, question.stage, badge)

    with qa_col:
        safe_stage = html.escape(question.stage)
        safe_badge = html.escape(badge)
        safe_question = html.escape(question.question)
        st.markdown(
            f"""
            <div class="ai-panel">
                <div class="ai-topline">
                    <span class="ai-dot"></span>
                    <span>面试官</span>
                    <span>·</span>
                    <span>{safe_stage}</span>
                    <span>·</span>
                    <span>{safe_badge}</span>
                </div>
                <div class="ai-question">{safe_question}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    if st.session_state.voice_mode:
        spoken_text = f"{intro_text} {question.question}".strip()
        render_interviewer_audio(
            spoken_text,
            key=f"{len(st.session_state.records)}_{question.is_follow_up}",
            voice_name=st.session_state.voice_style,

        )
    with qa_col:
        with st.expander("参考依据", expanded=False):
            st.write(question.reference_answer)
            if question.knowledge_points:
                st.caption("知识点：" + "、".join(question.knowledge_points))

    answer_key = f"answer_{len(st.session_state.records)}_{question.is_follow_up}"
    if st.session_state.voice_mode:
        st.caption("面试官会语音朗读问题，请在下方文本框输入回答。")

    answer = st.text_area(
        "你的回答",
        height=180,
        placeholder="请像真实面试一样作答。可以用：定义 -> 原理 -> 场景 -> 项目例子 的结构。",
        key=answer_key,
    )
    if st.button("提交回答", type="primary"):
        submit_answer(engine, profile, role, question, answer)
        st.rerun()

    st.markdown("**面试记录**")
    if not st.session_state.records:
        st.info("还没有答题记录。")
    for i, record in enumerate(st.session_state.records, 1):
        label = "追问" if record.question.is_follow_up else "主问题"
        with st.expander(f"{i}. {record.question.stage} - {label} - {record.score}分"):
            st.write(record.question.question)
            st.markdown("**回答**")
            st.write(record.answer or "未作答")
            st.markdown("**反馈**")
            st.write(record.feedback)


def render_report(profile: ResumeProfile) -> None:
    st.subheader("综合能力评估报告")
    if st.button("根据当前记录生成/刷新报告"):
        report = build_report(profile, st.session_state.records)
        st.session_state.report = report
        st.session_state.report_path = save_report(profile, report)

    report = st.session_state.report
    if not report:
        st.info("完成几道题后生成报告，评估会更有参考价值。")
        return

    c1, c2 = st.columns([1, 2])
    c1.metric("总分", f"{report.total_score}/100")
    with c2:
        render_radar(report.dimension_scores)

    st.markdown("**优势**")
    for item in report.strengths:
        st.write(f"- {item}")

    st.markdown("**短板**")
    for item in report.weaknesses:
        st.write(f"- {item}")

    st.markdown("**可落地改进建议**")
    for item in report.action_items:
        st.write(f"- {item}")

    if st.session_state.report_path:
        st.success(f"报告已保存：{st.session_state.report_path}")
    with st.expander("报告 JSON"):
        st.json(report.model_dump())


def render_sidebar() -> None:
    llm = LLMClient()
    st.sidebar.title("AI模拟面试")
    st.sidebar.caption("计算机专业校招面试原型")
    if llm.enabled:
        st.sidebar.success(f"大模型已启用：{llm.model}")
    else:
        st.sidebar.warning("大模型未启用：当前使用本地规则")
    if st.sidebar.button("重置本次面试"):
        st.session_state.current_question = None
        st.session_state.records = []
        st.session_state.report = None
        st.session_state.report_path = ""
        st.rerun()
    st.sidebar.markdown("---")
    st.sidebar.write("演示闭环")
    st.sidebar.write("上传简历 -> 结构化解析 -> 主动提问 -> 针对回答追问 -> 综合报告")


def main() -> None:
    init_state()
    inject_global_styles()
    render_sidebar()
    engine = InterviewEngine()

    st.markdown('<div class="hero-badge">2026 利兹科技月 · AI 模拟面试与能力提升软件赛</div>', unsafe_allow_html=True)
    st.title("AI 模拟面试与能力提升软件")
    st.markdown(
        """
        <div class="chip-row">
            <span class="chip">简历驱动</span>
            <span class="chip">DeepSeek 面试官</span>
            <span class="chip">语音朗读</span>
            <span class="chip">RAG 知识考察</span>
            <span class="chip">项目深挖</span>
            <span class="chip">五维度评分</span>
            <span class="chip">能力报告</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    upload_tab, interview_tab, report_tab = st.tabs(["简历解析", "模拟面试", "评估报告"])

    with upload_tab:
        uploaded_file = st.file_uploader("上传 PDF 简历", type=["pdf"])
        if uploaded_file and st.button("解析简历", type="primary"):
            with st.spinner("正在解析简历..."):
                path = save_uploaded_resume(uploaded_file)
                st.session_state.profile = parse_resume(Path(path))
                st.session_state.role = st.session_state.profile.target_role
                st.session_state.current_question = None
                st.session_state.records = []
                st.session_state.report = None
            st.success("简历解析完成")

        if st.session_state.profile:
            render_profile(st.session_state.profile)
        else:
            st.info("请先上传一份 PDF 简历。")

    with interview_tab:
        if st.session_state.profile:
            render_interview(engine, st.session_state.profile)
        else:
            st.warning("请先完成简历解析。")

    with report_tab:
        if st.session_state.profile:
            render_report(st.session_state.profile)
        else:
            st.warning("请先完成简历解析。")


if __name__ == "__main__":
    main()
