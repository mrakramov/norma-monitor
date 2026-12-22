"""The question-answering agent.

1. Claude (fast model) turns the question into a search plan: keywords in
   canonical Latin, adopted/draft, time window, sectors.
2. Full-text search finds the newest matching chunks, preferring the user's
   sectors.
3. Claude answers ONLY from those chunks and cites them as [1], [2].
   With no chunks found, the agent says so and makes no model call.
"""

from __future__ import annotations

import time
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai import templates as T
from app.ai.classify import sectors_text
from app.ai.llm import LLM
from app.ai.schemas import AnswerOut, QueryPlanOut
from app.config import get_settings
from app.models import QueryLog, Route, Sector, User
from app.services.search import Hit, search_chunks

NOT_FOUND = (
    "Бу савол бўйича платформа базасида мос ҳужжат топилмади. "
    "Саволни бошқача сўзлар билан ёзиб кўринг ёки соҳа филтрини кенгайтиринг."
)
MAX_SOURCES = 8


def plan_query(db: Session, question: str, llm: LLM) -> QueryPlanOut:
    return llm.parse(
        model=get_settings().ai_model_fast,
        system=prompts.plan_system(sectors_text(db)),
        content=question,
        output_type=QueryPlanOut,
        max_tokens=600,
    )


def retrieve(
    db: Session,
    plan: QueryPlanOut,
    question: str,
    preferred_sector_ids: list[int],
) -> list[Hit]:
    route = None if plan.route == "ANY" else Route(plan.route)
    since = date.today() - timedelta(days=plan.since_days) if plan.since_days else None
    keywords = plan.keywords or [question]

    plan_sector_ids = []
    if plan.sector_codes:
        plan_sector_ids = list(db.scalars(select(Sector.id).where(Sector.code.in_(plan.sector_codes))))
    sector_ids = preferred_sector_ids or plan_sector_ids

    hits = search_chunks(db, keywords, sector_ids=sector_ids or None, route=route, since=since, limit=MAX_SOURCES)
    if len(hits) < 3:  # widen: drop the sector filter, then the time window
        more = search_chunks(db, keywords, route=route, since=since, limit=MAX_SOURCES)
        if len(hits) + len(more) < 3 and since:
            more += search_chunks(db, keywords, route=route, limit=MAX_SOURCES)
        seen = {h.chunk.id for h in hits}
        for h in more:
            if h.chunk.id not in seen and len(hits) < MAX_SOURCES:
                hits.append(h)
                seen.add(h.chunk.id)
    return hits


def format_sources(hits: list[Hit]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        d = h.document
        status = "қабул қилинган" if d.route == Route.ADOPTED else "лойиҳа, ҳали қабул қилинмаган"
        kind = "ҳужжат матни" if h.chunk.kind.value == "TEXT" else "тасдиқланган хулоса"
        blocks.append(
            f"[{i}] {d.kind} {d.number} ({status}), {T.uz_date(d.doc_date)}\n"
            f"Номи: {d.title}\nЖой: {h.chunk.label} ({kind})\nМанба: {d.url}\n{h.chunk.text}"
        )
    return "\n\n".join(blocks)


def source_payload(hits: list[Hit]) -> list[dict]:
    return [
        {
            "n": i,
            "document_id": h.document.id,
            "title": h.document.title,
            "kind": h.document.kind,
            "number": h.document.number,
            "route": h.document.route.value,
            "date": h.document.doc_date.isoformat() if h.document.doc_date else None,
            "label": h.chunk.label,
            "url": h.document.url,
            "excerpt": h.chunk.text[:300],
        }
        for i, h in enumerate(hits, start=1)
    ]


def answer_question(
    db: Session,
    question: str,
    llm: LLM,
    *,
    user: User | None = None,
    sector_ids: list[int] | None = None,
    deep: bool = False,
) -> dict:
    s = get_settings()
    started = time.monotonic()
    plan = plan_query(db, question, llm)
    preferred = sector_ids if sector_ids is not None else [sec.id for sec in (user.sectors if user else [])]
    hits = retrieve(db, plan, question, preferred)

    model = s.ai_model_smart if deep else s.ai_model_fast
    if not hits:
        answer, found, used = NOT_FOUND, False, []
    else:
        out = llm.parse(
            model=model,
            system=prompts.ANSWER_SYSTEM,
            content=f"САВОЛ: {question}\n\nМАНБАЛАР:\n{format_sources(hits)}",
            output_type=AnswerOut,
            max_tokens=1500,
        )
        answer, found = out.answer.strip(), out.found
        used = [n for n in out.used_sources if 1 <= n <= len(hits)]

    sources = source_payload(hits)
    if used:
        sources = [src for src in sources if src["n"] in used]
    log = QueryLog(
        user_id=user.id if user else None,
        question=question,
        plan=plan.model_dump(),
        answer=answer,
        found=found,
        source_chunk_ids=[h.chunk.id for h in hits],
        model=model if hits else "",
        latency_ms=int((time.monotonic() - started) * 1000),
    )
    db.add(log)
    db.commit()
    return {"id": log.id, "answer": answer, "found": found, "sources": sources, "plan": plan.model_dump()}
