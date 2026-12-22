"""Public and member endpoints: documents, feed, search, the Q&A agent."""

from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.answer import answer_question
from app.ai.llm import AIOutputError, AIUnavailable, get_llm
from app.db import get_db
from app.deps import can_read_detailed, current_user, optional_user, question_limit
from app.models import DocStatus, Document, QueryLog, Route, Sector, User, document_sectors
from app.schemas import AskIn, AskOut, DocumentCard, DocumentDetail, FeedbackIn, Page, SectorOut, ShortSummary
from app.services.search import search_document_ids
from app.services.summaries import approved_summary, first_answer

router = APIRouter(tags=["documents"])


@router.get("/sectors", response_model=list[SectorOut])
def sectors(db: Session = Depends(get_db)):
    return db.scalars(select(Sector).order_by(Sector.id)).all()


def _card(db: Session, doc: Document) -> DocumentCard:
    card = DocumentCard.model_validate(doc)
    s = approved_summary(db, doc.id)
    if s:
        card.headline = (s.short or {}).get("headline", "")
        card.excerpt = first_answer(s.short)
    return card


def _list(db: Session, stmt, page: int, page_size: int) -> Page:
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    docs = db.scalars(
        stmt.order_by(Document.doc_date.desc().nullslast(), Document.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return Page(items=[_card(db, d) for d in docs], total=total or 0, page=page, page_size=page_size)


def _published(route: Route | None, sector_ids: list[int] | None):
    stmt = select(Document).where(Document.status == DocStatus.PUBLISHED)
    if route:
        stmt = stmt.where(Document.route == route)
    if sector_ids:
        sub = select(document_sectors.c.document_id).where(document_sectors.c.sector_id.in_(sector_ids))
        stmt = stmt.where(Document.id.in_(sub))
    return stmt


@router.get("/documents", response_model=Page)
def list_documents(
    route: Route | None = None,
    sector: list[int] | None = Query(default=None),
    q: str | None = Query(default=None, max_length=200),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = _published(route, sector)
    if q and q.strip():
        ids = search_document_ids(db, q.strip(), limit=200)
        stmt = stmt.where(Document.id.in_(ids or [-1]))
    return _list(db, stmt, page, page_size)


@router.get("/feed", response_model=Page)
def feed(
    route: Route | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Latest published documents in the user's sectors."""
    ids = [s.id for s in user.sectors]
    return _list(db, _published(route, ids or None), page, page_size)


@router.get("/documents/{doc_id}", response_model=DocumentDetail)
def get_document(doc_id: int, user: User | None = Depends(optional_user), db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if not doc or doc.status != DocStatus.PUBLISHED:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ҳужжат топилмади")
    s = approved_summary(db, doc.id)
    out = DocumentDetail.model_validate(doc)
    if s:
        out.short = ShortSummary.model_validate(s.short or {})
        out.telegram_text = s.telegram_text
        out.headline = (s.short or {}).get("headline", "")
        out.summary_id = s.id
        out.approved_at = s.approved_at
        out.ai_generated = s.ai_generated
        if can_read_detailed(user):
            out.detailed = s.detailed
            out.detailed_locked = False
    return out


def _questions_today(db: Session, user: User) -> int:
    start = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    return db.scalar(
        select(func.count()).select_from(QueryLog).where(QueryLog.user_id == user.id, QueryLog.created_at >= start)
    ) or 0


@router.post("/ask", response_model=AskOut)
def ask(body: AskIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit = question_limit(user)
    used = _questions_today(db, user)
    if used >= limit:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, f"Бугунги савол чегараси ({limit}) тугади")
    if body.deep and not can_read_detailed(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Чуқур таҳлил пулли тарифларда")
    try:
        result = answer_question(db, body.question, get_llm(), user=user, sector_ids=body.sector_ids, deep=body.deep)
    except (AIUnavailable, AIOutputError) as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, f"AI хизмати вақтинча ишламаяпти: {e}")
    return AskOut(**{k: result[k] for k in ("id", "answer", "found", "sources")}, remaining_today=max(0, limit - used - 1))


@router.post("/ask/{log_id}/feedback", status_code=204)
def ask_feedback(log_id: int, body: FeedbackIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    log = db.get(QueryLog, log_id)
    if not log or log.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Топилмади")
    log.feedback = body.score
    db.commit()
