"""Minimal synchronous Telegram Bot API client for the backend.

The API server uses it to send notifications and channel posts after an
editor approves a summary. The interactive bot (app/telegram/bot.py) uses
aiogram instead.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from app.config import get_settings

log = logging.getLogger(__name__)


class BotAPI:
    def __init__(self, token: str | None = None, client: httpx.Client | None = None):
        self.token = token if token is not None else get_settings().telegram_bot_token
        self.client = client or httpx.Client(timeout=20)

    @property
    def enabled(self) -> bool:
        return bool(self.token)

    def call(self, method: str, **payload: Any) -> dict | None:
        if not self.enabled:
            return None
        url = f"https://api.telegram.org/bot{self.token}/{method}"
        for attempt in range(3):
            try:
                resp = self.client.post(url, json={k: v for k, v in payload.items() if v is not None})
                data = resp.json()
            except (httpx.HTTPError, ValueError) as e:
                log.warning("telegram %s failed: %s", method, e)
                return None
            if data.get("ok"):
                return data.get("result")
            retry = (data.get("parameters") or {}).get("retry_after")
            if resp.status_code == 429 and retry and attempt < 2:
                time.sleep(min(int(retry), 30))
                continue
            # 403 = the user blocked the bot; not an error worth retrying.
            log.info("telegram %s: %s %s", method, resp.status_code, data.get("description"))
            return None
        return None

    def send_message(self, chat_id: int | str, text: str, buttons: list[list[dict]] | None = None) -> dict | None:
        return self.call(
            "sendMessage",
            chat_id=chat_id,
            text=text,
            parse_mode="HTML",
            link_preview_options={"is_disabled": True},
            reply_markup={"inline_keyboard": buttons} if buttons else None,
        )
