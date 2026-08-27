import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from src.services.llm_client import LLMClient


def main() -> None:
    llm = LLMClient()
    print(f"provider={llm.provider}")
    print(f"model={llm.model}")
    print(f"base_url={llm.base_url}")
    print(f"enabled={llm.enabled}")
    if not llm.enabled:
        print("LLM is not enabled. Please create .env and set OPENAI_API_KEY.")
        return

    result = llm.chat(
        [
            {"role": "system", "content": "你是一个简洁的助手。"},
            {"role": "user", "content": "请只回复：DeepSeek连接成功"},
        ]
    )
    print(result)


if __name__ == "__main__":
    main()
