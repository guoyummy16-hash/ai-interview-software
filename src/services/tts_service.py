from __future__ import annotations

import asyncio
import base64
import hashlib
import os
from pathlib import Path

import requests

from config.settings import DATA_DIR


TTS_DIR = DATA_DIR / "tts_cache"

VOICE_PROFILES = {
    "专业面试官": {
        "provider": "edge",
        "voice": "zh-CN-YunyangNeural",
        "rate": "-8%",
        "pitch": "-2Hz",
        "style_hint": "专业、沉稳、清晰",
    },
}


def available_voice_names() -> list[str]:
    return list(VOICE_PROFILES.keys())


def synthesize_to_data_uri(text: str, voice_name: str) -> str:
    audio_path = synthesize_to_file(text, voice_name)
    if audio_path is None or not audio_path.exists():
        return ""
    encoded = base64.b64encode(audio_path.read_bytes()).decode("ascii")
    return f"data:audio/mpeg;base64,{encoded}"


def synthesize_to_file(text: str, voice_name: str) -> Path | None:
    clean_text = " ".join(text.split())
    if not clean_text:
        return None

    profile = VOICE_PROFILES.get(voice_name, VOICE_PROFILES["专业面试官"])
    cache_key = _cache_key(clean_text, voice_name)
    out_path = TTS_DIR / f"{cache_key}.mp3"
    if out_path.exists() and out_path.stat().st_size > 0:
        return out_path

    TTS_DIR.mkdir(parents=True, exist_ok=True)

    if profile["provider"] == "gpt_sovits":
        result = _try_gpt_sovits(clean_text, voice_name, out_path)
        if result:
            return result
        fallback_name = profile.get("fallback", "专业面试官")
        return synthesize_to_file(clean_text, fallback_name)

    return _try_edge_tts(clean_text, profile, out_path)


def _try_edge_tts(text: str, profile: dict, out_path: Path) -> Path | None:
    try:
        import edge_tts

        async def _run() -> None:
            communicate = edge_tts.Communicate(
                text=text,
                voice=profile["voice"],
                rate=profile["rate"],
                pitch=profile["pitch"],
            )
            await communicate.save(str(out_path))

        asyncio.run(_run())
        if out_path.exists() and out_path.stat().st_size > 0:
            return out_path
    except Exception:
        return None
    return None


def _try_gpt_sovits(text: str, voice_name: str, out_path: Path) -> Path | None:
    base_url = os.getenv("GPT_SOVITS_URL", "").strip().rstrip("/")
    if not base_url:
        return None

    try:
        response = requests.post(
            f"{base_url}/tts",
            json={
                "text": text,
                "voice": voice_name,
                "format": "mp3",
            },
            timeout=20,
        )
        if response.ok and response.content:
            out_path.write_bytes(response.content)
            if out_path.stat().st_size > 0:
                return out_path
    except Exception:
        return None
    return None


def _cache_key(text: str, voice_name: str) -> str:
    digest = hashlib.sha256(f"{voice_name}|{text}".encode("utf-8")).hexdigest()
    return digest[:24]
