"""Thin wrapper around the Claude API.

All AI calls go through `LLM.parse`, which asks Claude for JSON that matches
a Pydantic model (structured outputs). Tests swap in a fake with `set_llm`.
The system prompt is sent with prompt caching, so the long template rules
are paid in full only once every few minutes.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel

from app.config import get_settings

log = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class AIUnavailable(RuntimeError):
    """No API key configured, or the API could not be reached."""


class AIOutputError(RuntimeError):
    """The model answered, but not in the expected format."""


class LLM(Protocol):
    def parse(
        self,
        *,
        model: str,
        system: str,
        content: str | list[dict[str, Any]],
        output_type: type[T],
        max_tokens: int = 4000,
    ) -> T: ...


class ClaudeLLM:
    def __init__(self, api_key: str | None = None):
        key = api_key if api_key is not None else get_settings().anthropic_api_key
        if not key:
            raise AIUnavailable("ANTHROPIC_API_KEY sozlanmagan")
        import anthropic

        self._client = anthropic.Anthropic(api_key=key, max_retries=3)

    def parse(
        self,
        *,
        model: str,
        system: str,
        content: str | list[dict[str, Any]],
        output_type: type[T],
        max_tokens: int = 4000,
    ) -> T:
        import anthropic

        started = time.monotonic()
        try:
            resp = self._client.messages.parse(
                model=model,
                max_tokens=max_tokens,
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                messages=[{"role": "user", "content": content}],
                output_format=output_type,
            )
        except anthropic.APIConnectionError as e:
            raise AIUnavailable(f"Claude API'ga ulanib bo'lmadi: {e}") from e
        except anthropic.APIStatusError as e:
            raise AIUnavailable(f"Claude API xatosi {e.status_code}: {e.message}") from e

        usage = getattr(resp, "usage", None)
        log.info(
            "claude model=%s in=%s out=%s cache_read=%s %.1fs",
            model,
            getattr(usage, "input_tokens", "?"),
            getattr(usage, "output_tokens", "?"),
            getattr(usage, "cache_read_input_tokens", "?"),
            time.monotonic() - started,
        )
        parsed = getattr(resp, "parsed_output", None)
        if parsed is None:
            raise AIOutputError(f"Model javobi kutilgan formatda emas (stop_reason={resp.stop_reason})")
        return parsed


_override: LLM | None = None


def set_llm(llm: LLM | None) -> None:
    """Replace the LLM (used by tests)."""
    global _override
    _override = llm


def get_llm() -> LLM:
    if _override is not None:
        return _override
    return ClaudeLLM()
