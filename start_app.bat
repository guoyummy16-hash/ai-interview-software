@echo off
chcp 65001 >nul 2>nul
cd /d "%~dp0"
title AI模拟面试与能力提升软件
color 0B

echo.
echo ========================================
echo   AI模拟面试与能力提升软件 - 启动中
echo ========================================
echo.

REM 检查 Python
where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未找到 Python，请先安装 Python 3.10+ 并添加到 PATH。
  echo        下载地址: https://www.python.org/downloads/
  pause
  exit /b 1
)
echo [OK] Python 已就绪

REM 检查虚拟环境
if not exist ".venv\Scripts\python.exe" (
  echo [进度] 正在创建虚拟环境...
  python -m venv .venv
  if errorlevel 1 (
    echo [错误] 虚拟环境创建失败。
    pause
    exit /b 1
  )
)
echo [OK] 虚拟环境已就绪

REM 检查依赖是否已安装（只在缺失时才安装）
".venv\Scripts\python.exe" -c "import streamlit" >nul 2>nul
if errorlevel 1 (
  echo [进度] 首次运行，正在安装核心依赖（可能需要几分钟）...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
  if errorlevel 1 (
    echo [错误] 核心依赖安装失败。
    pause
    exit /b 1
  )
) else (
  echo [OK] 核心依赖已安装
)

REM 检查 .env
if not exist ".env" (
  echo [警告] 未找到 .env 文件，将使用本地规则模式运行（不调用 DeepSeek 大模型）。
  echo        如需启用 DeepSeek 大模型，请在当前文件夹下创建 .env 文件，填入以下内容：
  echo        LLM_PROVIDER=compatible
  echo        OPENAI_API_KEY=你的API Key
  echo        OPENAI_BASE_URL=https://api.deepseek.com
  echo        OPENAI_MODEL=deepseek-chat
  echo        或直接复制 .env.deepseek.example 文件，填入 API Key 即可。
  echo.
  choice /c YN /m "是否继续启动（本地规则模式）"
  if errorlevel 2 exit /b 0
)

echo.
echo ========================================
echo   正在启动应用...
echo   浏览器访问: http://localhost:8501
echo   按 Ctrl+C 可停止
echo ========================================
echo.

".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8501 --browser.gatherUsageStats false

echo.
echo 应用已停止。
pause
