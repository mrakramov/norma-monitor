"""Processing pipeline: OCR -> index -> classify -> summarize -> wait for editor.

Every AI draft lands in the editor's review queue (status DRAFT). Nothing is
published to readers until a lawyer-editor approves it.
"""

from __future__ import annotations

import logging

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.ai.classify import classify_document
from app.ai.llm import AIOutputError, AIUnavailable, LLM, get_llm
from app.ai.ocr import ocr_pdf
from app.ai.summarize import generate_summary
from app.models import DocStatus, Document, Summary, SummaryStatus
from app.services.ingest import index_text

log = logging.getLogger(__name__)


def next_version(db: Session, doc_id: int) -> int:
    return (db.scalar(select(func.max(Summary.version)).where(Summary.document_id == doc_id)) or 0) + 1


def process_document(
    db: Session,
    doc_id: int,
    llm: LLM | None = None,
    *,
    pdf: bytes | None = None,
    instructions: str = "",
) -> Summary | None:
    doc = db.get(Document, doc_id)
    if doc is None:
        return None
    try:
        llm = llm or get_llm()
        doc.status = DocStatus.PROCESSING
        doc.error = ""
        db.commit()

        if not doc.text and pdf:
            doc.text = ocr_pdf(pdf, llm)
            doc.scope_read = "Матн скан нусхадан сунъий интеллект ёрдамида ўқилган (OCR); муҳаррир текшириши керак."
        if not doc.text:
            doc.status = DocStatus.NEEDS_OCR
            doc.error = "Ҳужжат матни йўқ: PDF юкланг ёки матнни қўлда киритинг."
            db.commit()
            return None

        index_text(db, doc)
        classify_document(db, doc, llm)
        draft = generate_summary(db, doc, llm, instructions=instructions)

        # Older unreviewed drafts are replaced by the new one.
        db.execute(
            update(Summary)
            .where(Summary.document_id == doc.id, Summary.status == SummaryStatus.DRAFT)
            .values(status=SummaryStatus.SUPERSEDED)
        )
        summary = Summary(
            document_id=doc.id,
            version=next_version(db, doc.id),
            status=SummaryStatus.DRAFT,
            detailed=draft.detailed,
            short=draft.short,
            telegram_text=draft.telegram_text,
            issues=draft.issues,
            model=draft.model,
            ai_generated=True,
            notes=f"Кўрсатма: {instructions}" if instructions else "",
        )
        db.add(summary)
        if not doc.scope_read:
            doc.scope_read = draft.scope_read
        has_published = db.scalar(
            select(func.count()).select_from(Summary).where(
                Summary.document_id == doc.id, Summary.status == SummaryStatus.APPROVED
            )
        )
        doc.status = DocStatus.PUBLISHED if has_published else DocStatus.SUMMARIZED
        db.commit()
        return summary
    except (AIUnavailable, AIOutputError) as e:
        db.rollback()
        _fail(db, doc_id, str(e))
    except Exception as e:  # keep the queue moving; the error is shown in the admin panel
        log.exception("processing document %s failed", doc_id)
        db.rollback()
        _fail(db, doc_id, f"{type(e).__name__}: {e}")
    return None


def _fail(db: Session, doc_id: int, message: str) -> None:
    doc = db.get(Document, doc_id)
    if doc:
        doc.status = DocStatus.FAILED
        doc.error = message[:2000]
        db.commit()


def process_pending(db: Session, limit: int = 20, llm: LLM | None = None) -> int:
    ids = db.scalars(
        select(Document.id).where(Document.status == DocStatus.TEXT_READY).order_by(Document.id).limit(limit)
    ).all()
    done = 0
    for doc_id in ids:
        if process_document(db, doc_id, llm) is not None:
            done += 1
    return done
