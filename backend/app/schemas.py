"""Request and response models of the HTTP API."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import DocStatus, Plan, Role, Route, Source, SummaryStatus


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SectorOut(ORM):
    id: int
    code: str
    name: str
    description: str = ""


class UserOut(ORM):
    id: int
    email: str
    full_name: str
    organization: str
    role: Role
    plan: Plan
    plan_until: date | None
    sectors: list[SectorOut]
    sector_limit: int = 0
    can_read_detailed: bool = False
    telegram_id: int | None = None
    telegram_username: str = ""
    notify_telegram: bool = True


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=200)
    organization: str = Field(default="", max_length=300)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    start_param: str = ""  # Mini App deep link, e.g. "doc_12"


class TelegramAuthIn(BaseModel):
    init_data: str = Field(min_length=10, max_length=4096)


class NotificationsIn(BaseModel):
    telegram: bool


class SectorsIn(BaseModel):
    sector_ids: list[int]


class ShortSummary(BaseModel):
    headline: str = ""
    status_line: str = ""
    answers: list[dict] = []


class DocumentCard(ORM):
    id: int
    route: Route
    kind: str
    number: str
    title: str
    authority: str
    url: str
    doc_date: date | None
    discussion_end: date | None
    sectors: list[SectorOut]
    headline: str = ""
    excerpt: str = ""  # first answer of the short summary


class DocumentDetail(DocumentCard):
    effective_text: str
    discussion_start: date | None
    scope_read: str
    short: ShortSummary | None = None
    telegram_text: str = ""
    detailed: dict | None = None
    detailed_locked: bool = True
    summary_id: int | None = None
    approved_at: datetime | None = None
    ai_generated: bool = True


class Page(BaseModel):
    items: list[DocumentCard]
    total: int
    page: int
    page_size: int


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    sector_ids: list[int] | None = None
    deep: bool = False


class AskOut(BaseModel):
    id: int
    answer: str
    found: bool
    sources: list[dict]
    remaining_today: int


class FeedbackIn(BaseModel):
    score: int = Field(ge=-1, le=1)


# --- Admin ---


class SummaryAdminOut(ORM):
    id: int
    document_id: int
    version: int
    status: SummaryStatus
    detailed: dict
    short: dict
    telegram_text: str
    issues: list
    model: str
    ai_generated: bool
    notes: str
    editor_id: int | None
    approved_at: datetime | None
    created_at: datetime


class AdminDocumentOut(ORM):
    id: int
    source: Source
    external_id: str
    route: Route
    status: DocStatus
    kind: str
    number: str
    title: str
    authority: str
    url: str
    doc_date: date | None
    discussion_start: date | None
    discussion_end: date | None
    effective_text: str
    scope_read: str
    error: str
    sectors: list[SectorOut]
    created_at: datetime
    text_length: int = 0


class ReviewQueueItem(BaseModel):
    summary_id: int
    document_id: int
    route: Route
    number: str
    title: str
    headline: str
    errors: int
    warnings: int
    created_at: datetime


class SummaryEditIn(BaseModel):
    detailed: dict | None = None
    short: dict | None = None
    notes: str | None = None


class ApproveIn(BaseModel):
    force: bool = False  # approve despite rule errors (editor's responsibility)


class RejectIn(BaseModel):
    reason: str = Field(min_length=3)


class RegenerateIn(BaseModel):
    instructions: str = ""


class ManualDocumentIn(BaseModel):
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
    process: bool = True


class UserAdminIn(BaseModel):
    role: Role | None = None
    plan: Plan | None = None
    plan_until: date | None = None
    is_active: bool | None = None
