"""Write the detailed and short summaries with Claude.

Order follows the template rules: the detailed summary is written first, and
the short (Telegram) summary is derived from its "Қисқача" section, so facts,
dates and numbers match in both.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.ai import prompts
from app.ai import templates as T
from app.ai import telegram, validate
from app.ai.classify import sectors_text
from app.ai.llm import LLM
from app.ai.schemas import DetailedOut, ShortOut
from app.config import get_settings
from app.models import Document, Route


@dataclass
class SummaryDraft:
    detailed: dict
    short: dict
    telegram_text: str
    issues: list[dict] = field(default_factory=list)
    scope_read: str = ""
    model: str = ""


def document_context(doc: Document, max_chars: int) -> tuple[str, str]:
    """Header + text for the prompt, and the "what was read" note."""
    text = doc.text or ""
    if len(text) > max_chars:
        body = text[:max_chars]
        scope = (
            f"Матннинг дастлабки {max_chars:,} белгиси ўқилган, умумий ҳажм {len(text):,} белги; "
            "қолган қисми (кўпинча иловалар) таҳлил қилинмаган."
        ).replace(",", " ")
    else:
        body = text
        scope = "Ҳужжат матни тўлиқ ўқилган."
    head = [
        f"Йўналиш: {'қабул қилинган ҳужжат' if doc.route == Route.ADOPTED else 'НҲҲ лойиҳаси'}",
        f"Номи: {doc.title}",
        f"Тури: {doc.kind}",
        f"Рақами: {doc.number}",
        f"Санаси: {T.uz_date(doc.doc_date)}",
        f"Орган / ишлаб чиқувчи: {doc.authority}",
        f"Кучга кириш: {doc.effective_text}",
        f"Манба: {doc.url}",
        f"Соҳалар: {', '.join(s.name for s in doc.sectors)}",
        f"Ўқилган ҳажм: {scope}",
    ]
    if doc.route == Route.DRAFT:
        head.append(
            f"Муҳокама: {T.uz_date(doc.discussion_start)} – {T.uz_date(doc.discussion_end)}"
        )
    return "\n".join(head) + "\n\nҲУЖЖАТ МАТНИ:\n" + body, scope


def normalize_detailed(out: DetailedOut, route: Route) -> dict:
    titles = dict(T.SECTIONS[route])
    return {
        "passport": {item.key: item.value.strip() for item in out.passport},
        "sections": [
            {
                "key": s.key,
                "title": titles.get(s.key, s.key),
                "paragraphs": [p.strip() for p in s.paragraphs if p and p.strip()],
            }
            for s in out.sections
        ],
    }


def build_short(out: ShortOut, doc: Document) -> dict:
    questions = T.SHORT_QUESTIONS[doc.route]
    return {
        "headline": out.headline.strip(),
        "status_line": T.status_line(doc.route, doc.kind, doc.number, doc.doc_date, doc.authority),
        "answers": [
            {"question": q, "answer": (out.answers[i].strip() if i < len(out.answers) else "")}
            for i, (q, _) in enumerate(questions)
        ],
    }


def platform_url(doc: Document) -> str:
    return f"{get_settings().public_site_url.rstrip('/')}/hujjat/{doc.id}"


def render_and_validate_short(short: dict, doc: Document) -> tuple[str, list[dict]]:
    tg = telegram.render(short, doc.route, doc.url, platform_url(doc))
    return tg, validate.validate_short(short, doc.route, tg)


def generate_summary(db: Session, doc: Document, llm: LLM, instructions: str = "") -> SummaryDraft:
    s = get_settings()
    context, scope = document_context(doc, s.ai_max_doc_chars)
    if instructions:
        context = f"МУҲАРРИР КЎРСАТМАСИ: {instructions}\n\n" + context

    # 1) Detailed summary (+ one repair round if it breaks the rules).
    system = prompts.detailed_system(doc.route, sectors_text(db))
    out = llm.parse(model=s.ai_model_smart, system=system, content=context, output_type=DetailedOut, max_tokens=8000)
    detailed = normalize_detailed(out, doc.route)
    issues = validate.validate_detailed(detailed, doc.route)
    for _ in range(s.ai_repair_attempts):
        if not validate.has_errors(issues):
            break
        repair = (
            context
            + "\n\nОЛДИНГИ ЖАВОБ:\n"
            + json.dumps(out.model_dump(), ensure_ascii=False)
            + "\n\n"
            + prompts.repair_instruction(issues)
        )
        out = llm.parse(model=s.ai_model_smart, system=system, content=repair, output_type=DetailedOut, max_tokens=8000)
        detailed = normalize_detailed(out, doc.route)
        issues = validate.validate_detailed(detailed, doc.route)
    detailed["passport"]["oqilgan_hajm"] = detailed["passport"].get("oqilgan_hajm") or scope

    # 2) Short summary, derived from the detailed one.
    by_key = {sec["key"]: sec for sec in detailed["sections"]}
    basis = {
        "qisqacha": by_key.get("qisqacha", {}).get("paragraphs", []),
        "tatbiq": by_key.get("tatbiq", {}).get("paragraphs", []),
        "tasir": by_key.get("tasir", {}).get("paragraphs", []),
        "harakat": by_key.get("harakat", {}).get("paragraphs", []),
        "passport": detailed["passport"],
    }
    short_content = (
        f"Ҳужжат: {doc.kind} {doc.number}, {T.uz_date(doc.doc_date)}\n"
        f"Муҳокама тугаши: {T.uz_date(doc.discussion_end)}\n\n"
        "БАТАФСИЛ ХУЛОСАДАН ПАРЧАЛАР:\n" + json.dumps(basis, ensure_ascii=False, indent=1)
    )
    short_sys = prompts.short_system(doc.route)
    sout = llm.parse(model=s.ai_model_smart, system=short_sys, content=short_content, output_type=ShortOut, max_tokens=1500)
    short = build_short(sout, doc)
    tg, short_issues = render_and_validate_short(short, doc)
    for _ in range(s.ai_repair_attempts):
        if not validate.has_errors(short_issues):
            break
        repair = (
            short_content
            + "\n\nОЛДИНГИ ЖАВОБ:\n"
            + json.dumps(sout.model_dump(), ensure_ascii=False)
            + "\n\n"
            + prompts.repair_instruction(short_issues)
        )
        sout = llm.parse(model=s.ai_model_smart, system=short_sys, content=repair, output_type=ShortOut, max_tokens=1500)
        short = build_short(sout, doc)
        tg, short_issues = render_and_validate_short(short, doc)

    return SummaryDraft(
        detailed=detailed,
        short=short,
        telegram_text=tg,
        issues=issues + short_issues,
        scope_read=scope,
        model=s.ai_model_smart,
    )
