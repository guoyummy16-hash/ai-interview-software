from pathlib import Path

import fitz

from src.utils.text_utils import normalize_text


def extract_pdf_text(pdf_path: Path) -> str:
    chunks: list[str] = []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            chunks.append(page.get_text("text"))
    return normalize_text("\n".join(chunks))
