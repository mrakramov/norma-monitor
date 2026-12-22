"""Reading and reviewing summaries."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai import validate
from app.ai.summarize import render_and_validate_short
from app.models import DocStatus, Document, ReviewEvent, Summary, SummaryStatus, User
from app.services.ingest import index_summary


def first_answer(short: dict | None) -> str:
    answers = (short or {}).get("answers") or []
    first = answers[0] if answers else {}
    return first.get("answer", "") if isinstance(first, dict) else str(first)


def approved_summary(db: Session, doc_id: int) -> Summary | None:
    return db.scalar(
        select(Summary)
        .where(Summary.document_id == doc_id, Summary.status == SummaryStatus.APPROVED)
        .order_by(Summary.version.desc())
        .limit(1)
    )


def revalidate(summary: Summary, doc: Document) -> None:
    """Re-render the Telegram text and re-run the template checks."""
    tg, short_issues = render_and_validate_short(summary.short or {}, doc)
    summary.telegram_text = tg
    summary.issues = validate.validate_detailed(summary.detailed or {}, doc.route) + short_issues


def edit_summary(db: Session, summary: Summary, editor: User, detailed=None, short=None, notes=None) -> Summary:
    before = {"detailed": summary.detailed, "short": summary.short}
    doc = db.get(Document, summary.document_id)
    if detailed is not None:
        summary.detailed = detailed
    if short is not None:
        # The status line always comes from the document metadata.
        short = dict(short)
        short["status_line"] = (summary.short or {}).get("status_line", short.get("status_line", ""))
        summary.short = short
    if notes is not None:
        summary.notes = notes
    summary.ai_generated = False if (detailed is not None or short is not None) else summary.ai_generated
    revalidate(summary, doc)
    db.add(ReviewEvent(summary_id=summary.id, user_id=editor.id, action="EDIT", payload={"before": before}))
    db.commit()
    return summary


def approve_summary(db: Session, summary: Summary, editor: User) -> Summary:
    doc = db.get(Document, summary.document_id)
    db.execute(
        update(Summary)
        .where(Summary.document_id == doc.id, Summary.status == SummaryStatus.APPROVED, Summary.id != summary.id)
        .values(status=SummaryStatus.SUPERSEDED)
    )
    summary.status = SummaryStatus.APPROVED
    summary.editor_id = editor.id
    summary.approved_at = datetime.now(timezone.utc)
    passport = dict(summary.detailed.get("passport") or {})
    passport["holat"] = f"Муҳаррир тасдиқлаган, {summary.approved_at:%d.%m.%Y}"
    summary.detailed = {**summary.detailed, "passport": passport}
    doc.status = DocStatus.PUBLISHED
    index_summary(db, doc, summary)
    db.add(ReviewEvent(summary_id=summary.id, user_id=editor.id, action="APPROVE", payload={"issues": summary.issues}))
    db.commit()
    return summary


def reject_summary(db: Session, summary: Summary, editor: User, reason: str) -> Summary:
    summary.status = SummaryStatus.REJECTED
    summary.notes = (summary.notes + "\n" if summary.notes else "") + f"Рад этилди: {reason}"
    db.add(ReviewEvent(summary_id=summary.id, user_id=editor.id, action="REJECT", payload={"reason": reason}))
    doc = db.get(Document, summary.document_id)
    # The document stays out of the automatic queue; the editor decides
    # whether to regenerate. Its official text remains searchable.
    if not approved_summary(db, doc.id):
        doc.status = DocStatus.SUMMARIZED if doc.text else DocStatus.NEW
    db.commit()
    return summary
