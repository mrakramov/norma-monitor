"""Database models.

Search works on `Chunk.search_text`: every chunk is stored once more in a
canonical Latin form (see app/text/translit.py), so a question typed in Latin
finds a document written in Cyrillic and the other way round.
"""

from __future__ import annotations

import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    Computed,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(str, enum.Enum):
    USER = "USER"
    EDITOR = "EDITOR"  # lawyer-editor: reviews and approves AI drafts
    ADMIN = "ADMIN"


class Plan(str, enum.Enum):
    FREE = "FREE"
    PRO = "PRO"
    CORPORATE = "CORPORATE"


class Route(str, enum.Enum):
    ADOPTED = "ADOPTED"  # adopted legal act (lex.uz)
    DRAFT = "DRAFT"  # draft under public discussion (regulation.adliya.uz)


class Source(str, enum.Enum):
    LEX = "LEX"
    REGULATION = "REGULATION"
    MANUAL = "MANUAL"
    SEED = "SEED"


class DocStatus(str, enum.Enum):
    NEW = "NEW"  # metadata only, text not fetched yet
    NEEDS_OCR = "NEEDS_OCR"  # only a scanned image/PDF is available
    TEXT_READY = "TEXT_READY"
    PROCESSING = "PROCESSING"
    SUMMARIZED = "SUMMARIZED"  # AI draft exists, waiting for an editor
    PUBLISHED = "PUBLISHED"  # an approved summary exists
    FAILED = "FAILED"


class SummaryStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUPERSEDED = "SUPERSEDED"


class ChunkKind(str, enum.Enum):
    TEXT = "TEXT"  # part of the official document text
    SUMMARY = "SUMMARY"  # paragraph of an approved summary


user_sectors = Table(
    "user_sectors",
    Base.metadata,
    Column("user_id", ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("sector_id", ForeignKey("sectors.id", ondelete="CASCADE"), primary_key=True),
)

document_sectors = Table(
    "document_sectors",
    Base.metadata,
    Column("document_id", ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True),
    Column("sector_id", ForeignKey("sectors.id", ondelete="CASCADE"), primary_key=True),
)


class Sector(Base):
    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    full_name: Mapped[str] = mapped_column(String(200), default="")
    organization: Mapped[str] = mapped_column(String(300), default="")
    role: Mapped[Role] = mapped_column(Enum(Role, name="role"), default=Role.USER)
    plan: Mapped[Plan] = mapped_column(Enum(Plan, name="plan"), default=Plan.FREE)
    plan_until: Mapped[date | None] = mapped_column(Date)
    telegram_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    telegram_username: Mapped[str] = mapped_column(String(100), default="")
    notify_telegram: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    sectors: Mapped[list[Sector]] = relationship(secondary=user_sectors, lazy="selectin")


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("source", "external_id", name="uq_document_source_ext"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[Source] = mapped_column(Enum(Source, name="source"))
    external_id: Mapped[str] = mapped_column(String(100))
    route: Mapped[Route] = mapped_column(Enum(Route, name="route"))
    status: Mapped[DocStatus] = mapped_column(Enum(DocStatus, name="doc_status"), default=DocStatus.NEW, index=True)

    kind: Mapped[str] = mapped_column(String(200), default="")  # e.g. "Президент қарори"
    number: Mapped[str] = mapped_column(String(100), default="")  # e.g. "ПҚ-411"
    title: Mapped[str] = mapped_column(Text, default="")
    authority: Mapped[str] = mapped_column(String(300), default="")  # issuer, or developer for drafts
    url: Mapped[str] = mapped_column(String(1000), default="")
    doc_date: Mapped[date | None] = mapped_column(Date, index=True)
    effective_text: Mapped[str] = mapped_column(Text, default="")
    discussion_start: Mapped[date | None] = mapped_column(Date)
    discussion_end: Mapped[date | None] = mapped_column(Date)

    text: Mapped[str] = mapped_column(Text, default="")
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    scope_read: Mapped[str] = mapped_column(Text, default="")  # what part of the text was read
    error: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    sectors: Mapped[list[Sector]] = relationship(secondary=document_sectors, lazy="selectin")
    summaries: Mapped[list[Summary]] = relationship(
        back_populates="document", cascade="all, delete-orphan", order_by="Summary.version"
    )
    chunks: Mapped[list[Chunk]] = relationship(back_populates="document", cascade="all, delete-orphan")


class Summary(Base):
    """One version of the AI/editor summary of a document.

    `detailed` = {"passport": {...}, "sections": [{"key", "title", "paragraphs": [...]}]}
    `short`    = {"headline", "status_line", "answers": [{"question", "answer"}]}
    """

    __tablename__ = "summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[SummaryStatus] = mapped_column(
        Enum(SummaryStatus, name="summary_status"), default=SummaryStatus.DRAFT, index=True
    )
    detailed: Mapped[dict] = mapped_column(JSON, default=dict)
    short: Mapped[dict] = mapped_column(JSON, default=dict)
    telegram_text: Mapped[str] = mapped_column(Text, default="")
    issues: Mapped[list] = mapped_column(JSON, default=list)  # validator output
    model: Mapped[str] = mapped_column(String(100), default="")
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    editor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    document: Mapped[Document] = relationship(back_populates="summaries")


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = (Index("ix_chunks_tsv", "tsv", postgresql_using="gin"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    kind: Mapped[ChunkKind] = mapped_column(Enum(ChunkKind, name="chunk_kind"), default=ChunkKind.TEXT)
    ord: Mapped[int] = mapped_column(Integer, default=0)
    label: Mapped[str] = mapped_column(String(200), default="")  # e.g. "4-модда", "12-банд"
    text: Mapped[str] = mapped_column(Text)
    search_text: Mapped[str] = mapped_column(Text, default="")  # canonical Latin form
    tsv = mapped_column(
        TSVECTOR, Computed("to_tsvector('simple'::regconfig, coalesce(search_text, ''))", persisted=True)
    )

    document: Mapped[Document] = relationship(back_populates="chunks")


class ReviewEvent(Base):
    __tablename__ = "review_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    summary_id: Mapped[int] = mapped_column(ForeignKey("summaries.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(30))  # EDIT | APPROVE | REJECT | REGENERATE
    payload: Mapped[dict] = mapped_column(JSON, default=dict)  # before/after, reason
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QueryLog(Base):
    """Every question asked to the agent. Feeds quotas and the evaluation set."""

    __tablename__ = "query_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    question: Mapped[str] = mapped_column(Text)
    plan: Mapped[dict] = mapped_column(JSON, default=dict)
    answer: Mapped[str] = mapped_column(Text, default="")
    found: Mapped[bool] = mapped_column(Boolean, default=False)
    source_chunk_ids: Mapped[list] = mapped_column(JSON, default=list)
    model: Mapped[str] = mapped_column(String(100), default="")
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    feedback: Mapped[int | None] = mapped_column(Integer)  # +1 / -1
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
