"""Read scanned acts with Claude (PDF or image input)."""

from __future__ import annotations

import base64

from app.ai import prompts
from app.ai.llm import LLM
from app.ai.schemas import OcrOut
from app.config import get_settings


def ocr_pdf(data: bytes, llm: LLM) -> str:
    block = {
        "type": "document",
        "source": {"type": "base64", "media_type": "application/pdf", "data": base64.b64encode(data).decode()},
    }
    return _run(block, llm)


def ocr_image(data: bytes, media_type: str, llm: LLM) -> str:
    block = {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(data).decode()}}
    return _run(block, llm)


def _run(block: dict, llm: LLM) -> str:
    out = llm.parse(
        model=get_settings().ai_model_fast,
        system=prompts.OCR_SYSTEM,
        content=[block, {"type": "text", "text": "Ҳужжат матнини тўлиқ кўчир."}],
        output_type=OcrOut,
        max_tokens=16000,
    )
    return out.text.strip()
