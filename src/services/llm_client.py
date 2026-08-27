from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv

load_dotenv(override=True)

# Streamlit Cloud 部署时从 st.secrets 读取配置（本地 .env 优先）
try:
    import streamlit as st
    _st_secrets = st.secrets
    for _key in ("LLM_PROVIDER", "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL"):
        if not os.getenv(_key) or os.getenv(_key) in {"your_deepseek_api_key_here", ""}:
            _val = _st_secrets.get(_key, "")
            if _val:
                os.environ[_key] = _val
except Exception:
    pass


class LLMClient:
    def __init__(self) -> None:
        self.provider = os.getenv("LLM_PROVIDER", "mock").lower()
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.api_key = os.getenv("OPENAI_API_KEY", "")

    @property
    def enabled(self) -> bool:
        placeholder_keys = {"", "your_deepseek_api_key_here", "your_api_key_here", "你的DeepSeek API Key"}
        return self.provider in {"openai", "compatible"} and self.api_key not in placeholder_keys

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.2) -> str:
        if not self.enabled:
            return ""

        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
            )
            return response.choices[0].message.content or ""
        except Exception:
            return ""

    def json_chat(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        text = self.chat(messages)
        if not text:
            return {}
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}")
            if start >= 0 and end > start:
                return json.loads(text[start : end + 1])
            return {}
