# AI 模拟面试与能力提升软件

> 2026 利兹科技月 · AI 模拟面试与能力提升软件赛 · 参赛作品

面向计算机专业学生的校招模拟面试系统，覆盖简历解析、RAG 知识库出题、项目经历深挖、AI 语音朗读和五维度综合评估。

## 功能闭环

1. 上传 PDF 简历，自动提取技能栈、项目经历、教育背景、求职方向
2. 根据岗位和简历生成计算机基础面试题
3. AI 面试官语音朗读问题（Edge TTS 专业男声）
4. 文本输入回答，AI 实时评分并追问
5. 针对项目经历按 STAR 法则深度追问
6. 生成五维度综合评估报告

## 快速启动

**方式一：双击启动（推荐）**

双击 `start_app.bat` 或 `run.py`，脚本会自动创建虚拟环境、安装依赖并启动应用，浏览器自动打开 http://localhost:8501。

**方式二：手动启动**

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

如果暂时没有大模型 API Key，也可以直接演示。系统默认使用规则解析和本地知识库评分。

## DeepSeek 大模型配置

复制 `.env.deepseek.example` 为 `.env`，然后填写 DeepSeek API Key：

```text
LLM_PROVIDER=compatible
OPENAI_API_KEY=你的DeepSeek API Key
OPENAI_BASE_URL=https://api.deepseek.com
OPENAI_MODEL=deepseek-chat
```

配置后，系统会优先使用 DeepSeek 进行回答评分、反馈和追问生成。如果没有配置 Key，系统会自动回退到本地规则版，不影响演示。

## 语音朗读模式

模拟面试页支持"语音面试模式"。开启后，AI 面试官会自动语音朗读当前问题（使用免费的微软 Edge TTS 专业男声，不需要密钥）。如果没听清，点击"重复上次提问"按钮即可重新播放。

## 目录结构

```text
app.py                         Streamlit 入口
start_app.bat                  Windows 一键启动脚本
run.py                         Python 一键启动脚本
requirements.txt               依赖列表
config/
  settings.py                  应用配置
  prompts.py                  提示词模板
knowledge_base/                计算机面试知识库（6 个方向，137 条条目）
  algorithms.md                算法与数据结构（27 条）
  backend.md                   后端开发（30 条）
  computer_network.md          计算机网络（27 条）
  database.md                  数据库（19 条）
  operating_system.md          操作系统（22 条）
  software_engineering.md      软件工程（12 条）
src/
  models/schemas.py            Pydantic 数据结构
  services/
    interview_engine.py        面试流程引擎
    llm_client.py               DeepSeek/LLM 客户端
    evaluator.py               评分和报告生成
    resume_parser.py           简历解析
    rag_engine.py              RAG 知识检索
    tts_service.py             语音合成（Edge TTS）
    ai_interviewer.py          AI 面试官逻辑
    project_probe.py           项目深度分析
  utils/
    pdf_utils.py               PDF 处理
    text_utils.py              文本处理
scripts/
  build_kb_index.py            知识库加载检查
  build_kb_from_csnotes.py     从 CS-Notes 仓库构建知识库
  check_llm.py                 LLM 连接检查
data/
  resumes/                     上传的简历
  parsed/                      解析结果
  tts_cache/                   TTS 语音缓存
```

## 知识库来源

知识库全部来自 GitHub 权威开源仓库，经 DeepSeek API 自动转换为 Q&A 格式：

| 来源仓库 | Stars | 覆盖方向 | 条目数 |
|----------|-------|----------|--------|
| [CyC2018/CS-Notes](https://github.com/CyC2018/CS-Notes) | 185k+ | 算法、网络、OS、数据库、后端、软件工程 | 137 条 |

## 评分维度

系统按赛题要求的五个维度进行评分：

| 维度 | 权重 | 说明 |
|------|------|------|
| 基础知识掌握程度 | 25% | 对计算机基础概念和原理的掌握 |
| 项目理解深度 | 25% | 对项目技术细节、架构、难点的理解 |
| 回答逻辑性 | 20% | 思路是否清晰、是否结构化表达 |
| 表达完整性 | 15% | 是否完整覆盖要点、是否有遗漏 |
| 岗位匹配度 | 15% | 回答是否体现与目标岗位相关的技术和能力 |

## 技术栈

- **前端框架**: Streamlit
- **大模型**: DeepSeek (OpenAI 兼容接口)
- **语音合成**: Edge TTS (微软免费服务)
- **PDF 解析**: PyMuPDF
- **知识库**: 自研 RAG 引擎 + Markdown 知识库
- **开发语言**: Python 3.10+
