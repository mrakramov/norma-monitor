"""Turn fetched HTML or PDF into plain text."""

from __future__ import annotations

import hashlib
import io
import re

from bs4 import BeautifulSoup

# lex.uz marks the act text with classes that start with ACT_ (ACT_TEXT,
# ACT_TITLE, ...). Other sites fall back to the main content area.
_ACT_CLASS_RE = re.compile(r"^ACT_")
_FALLBACK_SELECTORS = ["article", "main", "#content", ".content", ".document", "body"]


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form"]):
        tag.decompose()

    act_blocks = soup.find_all(class_=_ACT_CLASS_RE)
    # Keep only the outermost ACT_* blocks so nested ones are not repeated.
    act_blocks = [b for b in act_blocks if not b.find_parent(class_=_ACT_CLASS_RE)]
    if act_blocks:
        lines = [b.get_text(" ", strip=True) for b in act_blocks]
        return normalize("\n".join(line for line in lines if line))

    for sel in _FALLBACK_SELECTORS:
        node = soup.select_one(sel)
        if node and len(node.get_text(strip=True)) > 200:
            return normalize(node.get_text("\n", strip=True))
    return normalize(soup.get_text("\n", strip=True))


def html_title(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    t = soup.title.get_text(" ", strip=True) if soup.title else ""
    return normalize(t.replace("\xa0", " "))


def html_has_only_images(html: str, min_text: int = 300) -> bool:
    """True when the page shows the act as scanned images (needs OCR)."""
    soup = BeautifulSoup(html, "html.parser")
    text_len = len(html_to_text(html))
    images = soup.find_all("img")
    pdf_links = [a for a in soup.find_all("a", href=True) if a["href"].lower().endswith(".pdf")]
    return text_len < min_text and (len(images) > 0 or len(pdf_links) > 0)


def pdf_to_text(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    pages = [(p.extract_text() or "") for p in reader.pages]
    return normalize("\n".join(pages))


def normalize(text: str) -> str:
    text = text.replace("\r", "").replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
