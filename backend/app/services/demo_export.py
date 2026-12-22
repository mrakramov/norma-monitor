"""Export published documents as static JSON for the GitHub Pages demo.

The demo site has no backend: the frontend is built with these files and
filters them in the browser. Used by .github/workflows/pages.yml.
"""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import DocStatus, Document, Sector
from app.schemas import DocumentDetail, SectorOut, ShortSummary
from app.services.summaries import approved_summary, first_answer
from app.text.translit import canonical


def export_demo(db: Session, out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    sectors = [SectorOut.model_validate(s).model_dump() for s in db.scalars(select(Sector).order_by(Sector.id))]
    docs = db.scalars(
        select(Document)
        .where(Document.status == DocStatus.PUBLISHED)
        .order_by(Document.doc_date.desc().nullslast(), Document.id.desc())
    ).all()

    items = []
    for doc in docs:
        s = approved_summary(db, doc.id)
        if not s:
            continue
        d = DocumentDetail.model_validate(doc)
        d.short = ShortSummary.model_validate(s.short or {})
        d.headline = d.short.headline
        d.excerpt = first_answer(s.short)
        d.telegram_text = s.telegram_text
        d.detailed = s.detailed
        d.detailed_locked = False
        d.summary_id = s.id
        d.approved_at = s.approved_at
        d.ai_generated = s.ai_generated
        row = d.model_dump(mode="json")
        # Canonical Latin text for the in-browser search (Cyrillic = Latin).
        paragraphs = " ".join(p for sec in (s.detailed or {}).get("sections", []) for p in sec.get("paragraphs", []))
        row["search"] = canonical(f"{doc.number} {doc.title} {d.headline} {paragraphs}")
        items.append(row)

    (out / "sectors.json").write_text(json.dumps(sectors, ensure_ascii=False), encoding="utf-8")
    (out / "documents.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    return len(items)
