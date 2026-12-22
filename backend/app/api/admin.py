"""Editor and admin endpoints: review queue, manual upload, users."""

from __future__ import annotations

import hashlib
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai import validate
from app.db import SessionLocal, get_db
from app.deps import admin_user, editor_user
from app.models import DocStatus, Document, QueryLog, ReviewEvent, Route, Source, Summary, SummaryStatus, User
from app.schemas import (
    AdminDocumentOut,
    ApproveIn,
    ManualDocumentIn,
    RegenerateIn,
    RejectIn,
    ReviewQueueItem,
    SummaryAdminOut,
    SummaryEditIn,
    UserAdminIn,
    UserOut,
)
from app.api.auth import user_out
from app.services.ingest import RawDocument, upsert_document
from app.services.pipeline import process_document
from app.services.summaries import approve_summary, edit_summary, reject_summary
from app.text.extract import pdf_to_text

router = APIRouter(prefix="/admin", tags=["admin"])

MAX_UPLOAD_BYTES = 30 * 1024 * 1024


def _run_pipeline(doc_id: int, pdf: bytes | None = None, instructions: str = "") -> None:
    db = SessionLocal()
    try:
        process_document(db, doc_id, pdf=pdf, instructions=instructions)
    finally:
        db.close()


def _doc_out(doc: Document) -> AdminDocumentOut:
    out = AdminDocumentOut.model_validate(doc)
    out.text_length = len(doc.text or "")
    return out


# --- Review queue ---


@router.get("/queue", response_model=list[ReviewQueueItem])
def queue(_: User = Depends(editor_user), db: Session = Depends(get_db)):
    rows = db.execute(
        select(Summary, Document)
        .join(Document, Document.id == Summary.document_id)
        .where(Summary.status == SummaryStatus.DRAFT)
        .order_by(Document.route.desc(), Document.discussion_end.asc().nullslast(), Summary.created_at)
    ).all()
    return [
        ReviewQueueItem(
            summary_id=s.id,
            document_id=d.id,
            route=d.route,
            number=d.number,
            title=d.title,
            headline=(s.short or {}).get("headline", ""),
            errors=sum(1 for i in s.issues if i.get("level") == "error"),
            warnings=sum(1 for i in s.issues if i.get("level") == "warning"),
            created_at=s.created_at,
        )
        for s, d in rows
    ]


def _summary(db: Session, summary_id: int) -> Summary:
    s = db.get(Summary, summary_id)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Хулоса топилмади")
    return s


@router.get("/summaries/{summary_id}")
def get_summary(summary_id: int, _: User = Depends(editor_user), db: Session = Depends(get_db)):
    s = _summary(db, summary_id)
    doc = db.get(Document, s.document_id)
    events = db.scalars(select(ReviewEvent).where(ReviewEvent.summary_id == s.id).order_by(ReviewEvent.id)).all()
    versions = db.scalars(
        select(Summary.id).where(Summary.document_id == doc.id).order_by(Summary.version)
    ).all()
    return {
        "summary": SummaryAdminOut.model_validate(s),
        "document": _doc_out(doc),
        "text": doc.text,
        "versions": versions,
        "events": [{"action": e.action, "user_id": e.user_id, "created_at": e.created_at} for e in events],
    }


@router.put("/summaries/{summary_id}", response_model=SummaryAdminOut)
def update_summary(summary_id: int, body: SummaryEditIn, editor: User = Depends(editor_user), db: Session = Depends(get_db)):
    s = _summary(db, summary_id)
    if s.status not in (SummaryStatus.DRAFT, SummaryStatus.APPROVED):
        raise HTTPException(status.HTTP_409_CONFLICT, "Бу версияни таҳрирлаб бўлмайди")
    return edit_summary(db, s, editor, body.detailed, body.short, body.notes)


def _publish_telegram(doc_id: int) -> None:
    from app.telegram.notify import publish_to_telegram

    db = SessionLocal()
    try:
        publish_to_telegram(db, doc_id)
    finally:
        db.close()


@router.post("/summaries/{summary_id}/approve", response_model=SummaryAdminOut)
def approve(
    summary_id: int,
    body: ApproveIn,
    tasks: BackgroundTasks,
    editor: User = Depends(editor_user),
    db: Session = Depends(get_db),
):
    s = _summary(db, summary_id)
    if s.status != SummaryStatus.DRAFT:
        raise HTTPException(status.HTTP_409_CONFLICT, "Фақат қоралама тасдиқланади")
    if validate.has_errors(s.issues) and not body.force:
        raise HTTPException(422, "Хулосада намуна қоидаларига зид хатолар бор")
    first_publication = s.document.status != DocStatus.PUBLISHED
    result = approve_summary(db, s, editor)
    if first_publication:  # corrections of a published summary are not re-sent
        tasks.add_task(_publish_telegram, s.document_id)
    return result


@router.post("/summaries/{summary_id}/reject", response_model=SummaryAdminOut)
def reject(summary_id: int, body: RejectIn, editor: User = Depends(editor_user), db: Session = Depends(get_db)):
    s = _summary(db, summary_id)
    if s.status != SummaryStatus.DRAFT:
        raise HTTPException(status.HTTP_409_CONFLICT, "Фақат қоралама рад этилади")
    return reject_summary(db, s, editor, body.reason)


# --- Documents ---


@router.get("/documents")
def list_documents(
    status_: DocStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    _: User = Depends(editor_user),
    db: Session = Depends(get_db),
):
    stmt = select(Document)
    if status_:
        stmt = stmt.where(Document.status == status_)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    docs = db.scalars(stmt.order_by(Document.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return {"items": [_doc_out(d) for d in docs], "total": total, "page": page, "page_size": page_size}


@router.get("/documents/{doc_id}")
def get_admin_document(doc_id: int, _: User = Depends(editor_user), db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ҳужжат топилмади")
    summaries = db.scalars(select(Summary).where(Summary.document_id == doc.id).order_by(Summary.version.desc())).all()
    return {
        "document": _doc_out(doc),
        "text": doc.text,
        "summaries": [{"id": s.id, "version": s.version, "status": s.status, "created_at": s.created_at} for s in summaries],
    }


@router.post("/documents", response_model=AdminDocumentOut, status_code=201)
def create_document(
    body: ManualDocumentIn, tasks: BackgroundTasks, _: User = Depends(editor_user), db: Session = Depends(get_db)
):
    ext = body.url or hashlib.sha256((body.title + body.text[:2000]).encode()).hexdigest()[:24]
    raw = RawDocument(
        source=Source.MANUAL,
        external_id=ext,
        route=body.route,
        url=body.url,
        title=body.title,
        kind=body.kind,
        number=body.number,
        authority=body.authority,
        doc_date=body.doc_date,
        discussion_start=body.discussion_start,
        discussion_end=body.discussion_end,
        text=body.text.strip(),
    )
    doc, changed = upsert_document(db, raw)
    db.commit()
    if body.process and doc.text and changed:
        tasks.add_task(_run_pipeline, doc.id)
    return _doc_out(doc)


@router.post("/documents/upload", response_model=AdminDocumentOut, status_code=201)
async def upload_document(
    tasks: BackgroundTasks,
    file: UploadFile = File(...),
    route: Route = Form(...),
    title: str = Form(""),
    kind: str = Form(""),
    number: str = Form(""),
    authority: str = Form(""),
    url: str = Form(""),
    doc_date: date | None = Form(None),
    discussion_end: date | None = Form(None),
    _: User = Depends(editor_user),
    db: Session = Depends(get_db),
):
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Файл 30 МБ дан катта")
    if not data.startswith(b"%PDF"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Фақат PDF файл қабул қилинади")
    try:
        text = pdf_to_text(data)
    except Exception:
        text = ""
    needs_ocr = len(text.strip()) < 300  # scanned PDF: let Claude read it
    raw = RawDocument(
        source=Source.MANUAL,
        external_id=url or hashlib.sha256(data).hexdigest()[:24],
        route=route,
        url=url,
        title=title or file.filename or "",
        kind=kind,
        number=number,
        authority=authority,
        doc_date=doc_date,
        discussion_end=discussion_end,
        text="" if needs_ocr else text,
        needs_ocr=needs_ocr,
    )
    doc, _changed = upsert_document(db, raw)
    db.commit()
    tasks.add_task(_run_pipeline, doc.id, data if needs_ocr else None)
    return _doc_out(doc)


@router.post("/documents/{doc_id}/process", status_code=202)
def reprocess(doc_id: int, body: RegenerateIn, tasks: BackgroundTasks, _: User = Depends(editor_user), db: Session = Depends(get_db)):
    doc = db.get(Document, doc_id)
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ҳужжат топилмади")
    if not doc.text:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Ҳужжат матни йўқ, PDF юкланг")
    tasks.add_task(_run_pipeline, doc.id, None, body.instructions)
    return {"status": "queued"}


@router.get("/stats")
def stats(_: User = Depends(editor_user), db: Session = Depends(get_db)):
    by_status = dict(db.execute(select(Document.status, func.count()).group_by(Document.status)).all())
    return {
        "documents": {k.value: v for k, v in by_status.items()},
        "drafts_waiting": db.scalar(select(func.count()).select_from(Summary).where(Summary.status == SummaryStatus.DRAFT)),
        "users": db.scalar(select(func.count()).select_from(User)),
        "questions": db.scalar(select(func.count()).select_from(QueryLog)),
        "questions_not_found": db.scalar(select(func.count()).select_from(QueryLog).where(QueryLog.found.is_(False))),
    }


# --- Users (admin only) ---


@router.get("/users", response_model=list[UserOut])
def users(_: User = Depends(admin_user), db: Session = Depends(get_db)):
    return [user_out(u) for u in db.scalars(select(User).order_by(User.id)).all()]


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserAdminIn, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Фойдаланувчи топилмади")
    for field in ("role", "plan", "plan_until", "is_active"):
        value = getattr(body, field)
        if value is not None:
            setattr(u, field, value)
    db.commit()
    return user_out(u)
