"""Tell Telegram users about a newly published summary in their sectors."""

from __future__ import annotations

import logging
import time
from html import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Document, User, user_sectors
from app.services.summaries import approved_summary, first_answer
from app.telegram.botapi import BotAPI
from app.telegram.links import channel_button, open_doc_button

log = logging.getLogger(__name__)


def notification_text(doc: Document, short: dict) -> str:
    kind = "Янги лойиҳа" if doc.route.value == "DRAFT" else "Янги ҳужжат"
    sectors = ", ".join(s.name for s in doc.sectors)
    lines = [f"<b>{kind}</b> · {escape(sectors)}", "", f"<b>{escape(short.get('headline', ''))}</b>"]
    if short.get("status_line"):
        lines.append(escape(short["status_line"]))
    answer = first_answer(short)
    if answer:
        lines += ["", escape(answer)]
    return "\n".join(lines)


def recipients(db: Session, doc: Document) -> list[User]:
    sector_ids = [s.id for s in doc.sectors]
    if not sector_ids:
        return []
    sub = select(user_sectors.c.user_id).where(user_sectors.c.sector_id.in_(sector_ids))
    return list(
        db.scalars(
            select(User).where(
                User.id.in_(sub), User.telegram_id.is_not(None), User.notify_telegram.is_(True), User.is_active.is_(True)
            )
        )
    )


def publish_to_telegram(db: Session, doc_id: int, api: BotAPI | None = None) -> dict:
    """Channel post + personal notifications. Returns counters."""
    api = api or BotAPI()
    stats = {"channel": False, "sent": 0}
    if not api.enabled:
        return stats
    doc = db.get(Document, doc_id)
    summary = approved_summary(db, doc_id) if doc else None
    if not summary:
        return stats

    channel = get_settings().telegram_channel_id
    if channel and summary.telegram_text:
        stats["channel"] = api.send_message(channel, summary.telegram_text, channel_button(doc.id)) is not None

    text = notification_text(doc, summary.short or {})
    for user in recipients(db, doc):
        if api.send_message(user.telegram_id, text, open_doc_button(doc.id)) is not None:
            stats["sent"] += 1
        time.sleep(0.05)  # stay well under Telegram's ~30 messages/second limit
    log.info("telegram publish doc=%s %s", doc_id, stats)
    return stats
