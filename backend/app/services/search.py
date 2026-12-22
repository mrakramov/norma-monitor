"""Full-text search over chunks, newest documents first among equals.

Search runs on the canonical Latin form of every chunk (PostgreSQL
`to_tsvector('simple', ...)` + prefix matching), so Cyrillic and Latin
spellings and most Uzbek suffixes match. A vector index (pgvector) can be
added later behind the same function without changing its callers.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from sqlalchemy import and_, func, literal_column, or_, select
from sqlalchemy.orm import Session

from app.models import Chunk, DocStatus, Document, Route, document_sectors
from app.text.translit import tokens

SEARCHABLE = (DocStatus.SUMMARIZED, DocStatus.PUBLISHED)
_SAFE = re.compile(r"^[a-z0-9]+$")


@dataclass
class Hit:
    chunk: Chunk
    document: Document
    rank: float


def build_tsquery(keywords: list[str]) -> str:
    """["davlat xarid", "Солиқ"] -> "(davlat:* & xarid:*) | (soliq:*)"."""
    groups = []
    for kw in keywords:
        parts = []
        for tok in tokens(kw):
            for piece in tok.split("-"):
                if _SAFE.match(piece) and (len(piece) >= 2 or piece.isdigit()):
                    parts.append(f"{piece}:*")
        if parts:
            groups.append("(" + " & ".join(parts) + ")")
    return " | ".join(dict.fromkeys(groups))


def search_chunks(
    db: Session,
    keywords: list[str],
    *,
    sector_ids: list[int] | None = None,
    route: Route | None = None,
    since: date | None = None,
    limit: int = 10,
    per_document: int = 3,
) -> list[Hit]:
    q = build_tsquery(keywords)
    if not q:
        return []
    tsq = func.to_tsquery(literal_column("'simple'::regconfig"), q)
    age_days = func.greatest(0, func.current_date() - func.coalesce(Document.doc_date, func.date(Document.created_at)))
    rank = func.ts_rank_cd(Chunk.tsv, tsq) * (1.0 + 1.0 / (1.0 + age_days / 30.0))

    stmt = (
        select(Chunk, Document, rank.label("rank"))
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.tsv.op("@@")(tsq), Document.status.in_(SEARCHABLE))
    )
    if route:
        stmt = stmt.where(Document.route == route)
    if since:
        stmt = stmt.where(or_(Document.doc_date >= since, and_(Document.doc_date.is_(None), func.date(Document.created_at) >= since)))
    if sector_ids:
        sub = select(document_sectors.c.document_id).where(document_sectors.c.sector_id.in_(sector_ids))
        stmt = stmt.where(Document.id.in_(sub))
    stmt = stmt.order_by(literal_column("rank").desc(), Document.doc_date.desc().nullslast()).limit(limit * 4)

    hits: list[Hit] = []
    per_doc: dict[int, int] = {}
    for chunk, doc, r in db.execute(stmt).all():
        if per_doc.get(doc.id, 0) >= per_document:
            continue
        per_doc[doc.id] = per_doc.get(doc.id, 0) + 1
        hits.append(Hit(chunk, doc, float(r)))
        if len(hits) >= limit:
            break
    return hits


def search_document_ids(db: Session, text: str, limit: int = 50, **filters) -> list[int]:
    seen: list[int] = []
    for h in search_chunks(db, [text], limit=limit, per_document=1, **filters):
        if h.document.id not in seen:
            seen.append(h.document.id)
    return seen
