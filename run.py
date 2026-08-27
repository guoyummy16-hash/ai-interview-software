"""AI模拟面试 - 启动脚本（双击运行即可）"""
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

VENV_PYTHON = os.path.join(".venv", "Scripts", "python.exe")
if not os.path.exists(VENV_PYTHON):
    print("首次运行，正在创建虚拟环境...")
    subprocess.check_call([sys.executable, "-m", "venv", ".venv"])
    print("虚拟环境创建完成。")

# 检查 streamlit 是否已安装
r = subprocess.run([VENV_PYTHON, "-c", "import streamlit"], capture_output=True)
if r.returncode != 0:
    print("正在安装核心依赖...")
    subprocess.check_call([VENV_PYTHON, "-m", "pip", "install", "-r", "requirements.txt", "-i", "https://pypi.tuna.tsinghua.edu.cn/simple"])

print("\n========================================")
print("  正在启动 AI 模拟面试...")
print("  浏览器访问: http://localhost:8501")
print("  按 Ctrl+C 停止")
print("========================================\n")

os.execv(VENV_PYTHON, [VENV_PYTHON, "-m", "streamlit", "run", "app.py", "--server.port", "8501", "--browser.gatherUsageStats", "false"])
