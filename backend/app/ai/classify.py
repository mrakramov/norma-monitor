from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai.llm import LLM
from app.ai.schemas import ClassifyOut
from app.config import get_settings
from app.models import Document, Sector

CLASSIFY_CHARS = 12_000  # the head of an act is enough to classify it


def sectors_text(db: Session) -> str:
    rows = db.scalars(select(Sector).order_by(Sector.id)).all()
    return "\n".join(f"{s.code}: {s.name} — {s.description}" for s in rows)


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None


def classify_document(db: Session, doc: Document, llm: LLM) -> ClassifyOut:
    s = get_settings()
    content = (
        f"Манба: {doc.url}\nМаълум номи: {doc.title}\nТури: {doc.kind}\nРақами: {doc.number}\n\n"
        f"Ҳужжат матни (бошланиши):\n{doc.text[:CLASSIFY_CHARS]}"
    )
    out = llm.parse(
        model=s.ai_model_fast,
        system=prompts.classify_system(sectors_text(db)),
        content=content,
        output_type=ClassifyOut,
        max_tokens=1500,
    )

    known = {sec.code: sec for sec in db.scalars(select(Sector)).all()}
    chosen = [known[c] for c in out.sector_codes if c in known][:3]
    if chosen:
        doc.sectors = chosen
    # Fill only what is still empty: collector metadata wins over the model.
    doc.title = doc.title or out.title
    doc.kind = doc.kind or out.kind
    doc.number = doc.number or out.number
    doc.authority = doc.authority or out.authority
    doc.effective_text = doc.effective_text or out.effective
    doc.doc_date = doc.doc_date or parse_date(out.doc_date)
    doc.discussion_end = doc.discussion_end or parse_date(out.discussion_end)
    return out
