"""Store fetched documents and keep their search index up to date."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Chunk, ChunkKind, DocStatus, Document, Route, Source, Summary
from app.text.chunker import chunk_text
from app.text.extract import content_hash
from app.text.translit import canonical


@dataclass
class RawDocument:
    """What a collector (or a manual upload) hands to the system."""

    source: Source
    external_id: str
    route: Route
    url: str = ""
    title: str = ""
    kind: str = ""
    number: str = ""
    authority: str = ""
    doc_date: date | None = None
    discussion_start: date | None = None
    discussion_end: date | None = None
    text: str = ""
    needs_ocr: bool = False
    pdf: bytes | None = field(default=None, repr=False)


def upsert_document(db: Session, raw: RawDocument) -> tuple[Document, bool]:
    """Insert a new document or update a known one.

    Returns (document, changed). `changed` is True for a new document or when
    the text changed (a new edition), which means it must be processed again.
    """
    doc = db.scalar(select(Document).where(Document.source == raw.source, Document.external_id == raw.external_id))
    new_hash = content_hash(raw.text) if raw.text else ""
    created = doc is None
    if created:
        doc = Document(source=raw.source, external_id=raw.external_id, route=raw.route)
        db.add(doc)

    for attr in ("url", "title", "kind", "number", "authority", "doc_date", "discussion_start", "discussion_end"):
        value = getattr(raw, attr)
        if value:
            setattr(doc, attr, value)

    changed = created
    if raw.text and new_hash != doc.content_hash:
        doc.text = raw.text
        doc.content_hash = new_hash
        doc.status = DocStatus.TEXT_READY
        changed = True
    elif raw.needs_ocr and not doc.text:
        doc.status = DocStatus.NEEDS_OCR
    db.flush()
    return doc, changed


def index_text(db: Session, doc: Document) -> int:
    """(Re)build the TEXT chunks of a document."""
    db.execute(delete(Chunk).where(Chunk.document_id == doc.id, Chunk.kind == ChunkKind.TEXT))
    chunks = chunk_text(doc.text or "")
    for c in chunks:
        db.add(
            Chunk(
                document_id=doc.id,
                kind=ChunkKind.TEXT,
                ord=c.ord,
                label=c.label,
                text=c.text,
                search_text=canonical(f"{doc.number} {doc.title} {c.label} {c.text}"),
            )
        )
    db.flush()
    return len(chunks)


def index_summary(db: Session, doc: Document, summary: Summary) -> int:
    """Index the paragraphs of an approved summary (one chunk per section)."""
    db.execute(delete(Chunk).where(Chunk.document_id == doc.id, Chunk.kind == ChunkKind.SUMMARY))
    n = 0
    headline = (summary.short or {}).get("headline", "")
    for i, sec in enumerate((summary.detailed or {}).get("sections", [])):
        body = "\n".join(sec.get("paragraphs", []))
        if not body.strip():
            continue
        label = f"хулоса: {sec.get('title', sec.get('key', ''))}"
        db.add(
            Chunk(
                document_id=doc.id,
                kind=ChunkKind.SUMMARY,
                ord=1000 + i,
                label=label,
                text=body,
                search_text=canonical(f"{doc.number} {doc.title} {headline} {body}"),
            )
        )
        n += 1
    db.flush()
    return n
