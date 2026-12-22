"""Render the short summary as a Telegram post (HTML parse mode)."""

from __future__ import annotations

from html import escape

from app.ai import templates as T
from app.models import Route


def render(short: dict, route: Route, source_url: str, platform_url: str) -> str:
    lines = [f"<b>{escape(short.get('headline', ''))}</b>", escape(short.get("status_line", "")), ""]
    for i, (question, _) in enumerate(T.SHORT_QUESTIONS[route]):
        answers = short.get("answers") or []
        if i >= len(answers):
            break
        a = answers[i]
        answer = a.get("answer", "") if isinstance(a, dict) else str(a)
        lines.append(f"<b>{escape(question)}</b>")
        lines.append(escape(answer))
    lines.append("")
    if source_url:
        lines.append(f"Манба: {escape(_short_url(source_url))}")
    if platform_url:
        lines.append(f'<a href="{escape(platform_url)}">Батафсил хулоса</a>: NormaMonitor платформасида')
    return "\n".join(lines).strip()


def _short_url(url: str) -> str:
    return url.replace("https://", "").replace("http://", "")
