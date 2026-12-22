"""Load the 12 sectors and the 20 real summaries from the 3.0 prototype.

The prototype summaries were prepared with AI and were NOT reviewed by a
lawyer; they are loaded as published so the platform has content to show,
with a note in the passport that says so.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import telegram
from app.ai import templates as T
from app.ai.validate import validate_detailed, validate_short
from app.config import get_settings
from app.models import DocStatus, Document, Route, Sector, Source, Summary, SummaryStatus
from app.services.ingest import index_summary

HERE = Path(__file__).parent
SEED_NOTE = "Прототип 3.0 дан кўчирилган; сунъий интеллект ёрдамида тайёрланган, юрист кўригидан ўтмаган"


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def seed_sectors(db: Session) -> int:
    added = 0
    for row in json.loads((HERE / "sectors.json").read_text(encoding="utf-8")):
        sec = db.scalar(select(Sector).where(Sector.code == row["code"]))
        if sec:
            sec.name, sec.description = row["name"], row["description"]
        else:
            db.add(Sector(**row))
            added += 1
    db.commit()
    return added


def _passport(row: dict, route: Route, sector_names: str) -> dict:
    if route == Route.ADOPTED:
        return {
            "hujjat": f"{row['kind']}, {row['number']}",
            "sana": T.uz_date(_d(row["doc_date"])),
            "kuchga_kirish": row["effective_text"],
            "soha": sector_names,
            "tasir_darajasi": "",
            "manba": row["url"],
            "oqilgan_hajm": row["scope_read"],
            "holat": SEED_NOTE,
        }
    return {
        "hujjat": f"{row['kind']}, {row['number']}",
        "ishlab_chiquvchi": row["authority"],
        "muhokama": f"{T.uz_date(_d(row['discussion_start']))} – {T.uz_date(_d(row['discussion_end']))}",
        "taklif_kuchga_kirish": row["effective_text"],
        "soha": sector_names,
        "dastlabki_baho": "",
        "manba": row["url"],
        "oqilgan_hajm": row["scope_read"],
        "holat": SEED_NOTE,
    }


def seed_documents(db: Session) -> int:
    sectors = {s.code: s for s in db.scalars(select(Sector)).all()}
    site = get_settings().public_site_url.rstrip("/")
    added = 0
    for row in json.loads((HERE / "real_documents.json").read_text(encoding="utf-8")):
        if db.scalar(select(Document).where(Document.source == Source.SEED, Document.external_id == row["external_id"])):
            continue
        route = Route(row["route"])
        doc = Document(
            source=Source.SEED,
            external_id=row["external_id"],
            route=route,
            status=DocStatus.PUBLISHED,
            kind=row["kind"],
            number=row["number"],
            title=row["title"],
            authority=row["authority"],
            url=row["url"],
            doc_date=_d(row["doc_date"]),
            discussion_start=_d(row["discussion_start"]),
            discussion_end=_d(row["discussion_end"]),
            effective_text=row["effective_text"],
            scope_read=row["scope_read"],
            sectors=[sectors[c] for c in row["sectors"] if c in sectors],
        )
        db.add(doc)
        db.flush()

        titles = dict(T.SECTIONS[route])
        detailed = {
            "passport": _passport(row, route, ", ".join(s.name for s in doc.sectors)),
            "sections": [
                {"key": s["key"], "title": titles[s["key"]], "paragraphs": s["paragraphs"]} for s in row["sections"]
            ],
        }
        short = {
            "headline": row["headline"],
            "status_line": T.status_line(route, doc.kind, doc.number, doc.doc_date, doc.authority),
            "answers": [{"question": q, "answer": a} for (q, _), a in zip(T.SHORT_QUESTIONS[route], row["answers"])],
        }
        tg = telegram.render(short, route, doc.url, f"{site}/hujjat/{doc.id}")
        summary = Summary(
            document_id=doc.id,
            version=1,
            status=SummaryStatus.APPROVED,
            detailed=detailed,
            short=short,
            telegram_text=tg,
            issues=validate_detailed(detailed, route) + validate_short(short, route, tg),
            model="prototype-3.0",
            ai_generated=True,
            notes=SEED_NOTE,
        )
        db.add(summary)
        db.flush()
        index_summary(db, doc, summary)
        added += 1
    db.commit()
    return added
