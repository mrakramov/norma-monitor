"""Split a legal act into chunks along its articles (модда) and items (банд).

Every chunk keeps a label such as "4-модда" or "12-банд", so the agent can
cite the exact place in the act that supports each claim.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_CHARS = 1800

# "4-модда.", "81-modda", "Модда 5", "IV боб", "1-§"
_ARTICLE_RE = re.compile(
    r"^\s*(?P<num>\d+(?:[-–]\d+)?)\s*[-–]\s*(?P<word>модда|modda|боб|bob|§)\b",
    re.IGNORECASE,
)
_ARTICLE_ALT_RE = re.compile(r"^\s*(?P<word>Модда|Modda|Статья)\s+(?P<num>\d+)", re.IGNORECASE)
# Numbered item of a decree or resolution: "1. ...", "12) ..."
_ITEM_RE = re.compile(r"^\s*(?P<num>\d{1,3})[.)]\s+\S")
_APPENDIX_RE = re.compile(r"^\s*(?P<num>\d+)?\s*[-–]?\s*(илова|ilova)\b", re.IGNORECASE)


@dataclass
class TextChunk:
    ord: int
    label: str
    text: str


def _label_for(line: str) -> str | None:
    m = _ARTICLE_RE.match(line)
    if m:
        word = m.group("word").lower()
        word = {"modda": "модда", "bob": "боб"}.get(word, word)
        return f"{m.group('num')}-{word}"
    m = _ARTICLE_ALT_RE.match(line)
    if m:
        return f"{m.group('num')}-модда"
    m = _APPENDIX_RE.match(line)
    if m and len(line) < 120:
        return f"{m.group('num')}-илова" if m.group("num") else "илова"
    m = _ITEM_RE.match(line)
    if m:
        return f"{m.group('num')}-банд"
    return None


def split_paragraphs(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n|\n", text)
    return [p.strip() for p in parts if p and p.strip()]


def chunk_text(text: str, max_chars: int = MAX_CHARS) -> list[TextChunk]:
    """Group paragraphs under the nearest article/item heading."""
    paragraphs = split_paragraphs(text)
    groups: list[tuple[str, list[str]]] = []
    current_label = "кириш"  # preamble before the first article/item
    current: list[str] = []
    in_article = False

    for p in paragraphs:
        label = _label_for(p)
        # Inside an article, numbered lines are its parts, not new items.
        if label and label.endswith("-банд") and in_article:
            label = None
        if label:
            if current:
                groups.append((current_label, current))
            current_label, current = label, [p]
            in_article = label.endswith("-модда")
        else:
            current.append(p)
    if current:
        groups.append((current_label, current))

    chunks: list[TextChunk] = []
    for label, paras in groups:
        buf: list[str] = []
        size = 0
        part = 0
        for p in paras:
            # A single huge paragraph is cut hard so no chunk exceeds the limit.
            while len(p) > max_chars:
                head, p = p[:max_chars], p[max_chars:]
                if buf:
                    chunks.append(TextChunk(0, _part_label(label, part), "\n".join(buf)))
                    part += 1
                    buf, size = [], 0
                chunks.append(TextChunk(0, _part_label(label, part), head))
                part += 1
            if size + len(p) > max_chars and buf:
                chunks.append(TextChunk(0, _part_label(label, part), "\n".join(buf)))
                part += 1
                buf, size = [], 0
            buf.append(p)
            size += len(p) + 1
        if buf:
            chunks.append(TextChunk(0, _part_label(label, part), "\n".join(buf)))

    for i, c in enumerate(chunks):
        c.ord = i
    return chunks


def _part_label(label: str, part: int) -> str:
    return label if part == 0 else f"{label} (давоми {part})"
