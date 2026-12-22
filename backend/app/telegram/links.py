"""Links into the Mini App."""

from __future__ import annotations

from app.config import get_settings


def webapp_doc_url(doc_id: int) -> str:
    """Opens the document inside the Mini App (for web_app buttons in private chats)."""
    base = get_settings().telegram_webapp_url.rstrip("/")
    return f"{base}/hujjat/?id={doc_id}" if base else ""


def startapp_link(doc_id: int | None = None) -> str:
    """t.me link that opens the bot's main Mini App (works in channels and groups too)."""
    s = get_settings()
    if not s.telegram_bot_username:
        return ""
    param = f"?startapp=doc_{doc_id}" if doc_id else "?startapp"
    return f"https://t.me/{s.telegram_bot_username}{param}"


def open_doc_button(doc_id: int, text: str = "Батафсил ўқиш") -> list[list[dict]] | None:
    url = webapp_doc_url(doc_id)
    return [[{"text": text, "web_app": {"url": url}}]] if url else None


def channel_button(doc_id: int) -> list[list[dict]] | None:
    """Channels do not allow web_app buttons: use a t.me link or the website."""
    url = startapp_link(doc_id) or f"{get_settings().public_site_url.rstrip('/')}/hujjat/{doc_id}"
    return [[{"text": "Батафсил хулоса", "url": url}]]
