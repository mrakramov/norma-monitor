"""Automatic checks of the template rules (namuna v2).

Each issue is {"level": "error"|"warning", "field": ..., "message": ...}.
Errors block approval (an editor can override); warnings are hints.
The same checks run on the AI draft and after every editor edit.
"""

from __future__ import annotations

import re

from app.ai import templates as T
from app.models import Route

_SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+(?=[«\"'(\dA-ZА-ЯЁЎҚҒҲ])")
_WORD_RE = re.compile(r"[\w\-ʻʼ'‘’]+", re.UNICODE)
_LIST_START = re.compile(r"^\s*(?:[-•*▪●]|\d{1,2}[.)])\s+")
_LABEL_LINE = re.compile(r"^\s*[\wʻʼ'‘’ ]{2,40}:\s")
_LEGAL_REF = re.compile(r"\d+\s*[-–]?\s*(модда|банд|қисм|илова|modda|band|qism|ilova)", re.IGNORECASE)
_ARTICLE_WORD = re.compile(r"\b(модда|моддаси|моддасига|банд|банди|бандига|modda|band)\w*", re.IGNORECASE)
_LATIN_WORD = re.compile(r"\b[A-Za-z]{3,}\b")
# Latin words allowed inside Cyrillic text (names and terms).
_LATIN_OK = {"telegram", "normamonitor", "lex", "uz", "gr", "id", "url", "pdf", "www", "https", "http", "adliya", "regulation"}


def sentences(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    return [s for s in _SENT_SPLIT.split(text) if s.strip()]


def word_count(sentence: str) -> int:
    return len(_WORD_RE.findall(sentence))


def _issue(level: str, field: str, message: str) -> dict:
    return {"level": level, "field": field, "message": message}


def _language_issues(text: str, route: Route, field: str) -> list[dict]:
    low = text.lower()
    issues = []
    forbidden = T.FORBIDDEN_IN_ADOPTED if route == Route.ADOPTED else T.FORBIDDEN_IN_DRAFT
    for pat in forbidden:
        if pat in low:
            kind = "Қабул қилинган ҳужжат лойиҳа тилида" if route == Route.ADOPTED else "Лойиҳа қабул қилинган ҳужжат тилида"
            issues.append(_issue("error", field, f"{kind} ёзилмайди: «{pat}»"))
    for pat in T.GENERIC_RATINGS:
        if pat in low:
            issues.append(_issue("error", field, f"Умумий баҳо ишлатилмайди: «{pat}»"))
    if "—" in text:
        issues.append(_issue("error", field, "Узун чизиқ (—) ишлатилмайди"))
    latin = [w for w in _LATIN_WORD.findall(text) if w.lower() not in _LATIN_OK]
    if latin and any(ch for ch in text if "\u0400" <= ch <= "\u04ff"):
        issues.append(_issue("warning", field, "Инглизча сўз бўлиши мумкин: " + ", ".join(sorted(set(latin))[:5])))
    return issues


def validate_paragraph(p: str, route: Route, field: str) -> list[dict]:
    issues = []
    sents = sentences(p)
    if len(sents) > T.PARAGRAPH_MAX_SENTENCES:
        issues.append(_issue("error", field, f"Абзацда {len(sents)} гап бор, {T.PARAGRAPH_MAX_SENTENCES} тадан ошмасин"))
    if len(p) > T.PARAGRAPH_MAX_CHARS:
        issues.append(_issue("error", field, f"Абзац {len(p)} белги, {T.PARAGRAPH_MAX_CHARS} тадан ошмасин"))
    if _LIST_START.match(p) or "\n-" in p or "\n•" in p:
        issues.append(_issue("error", field, "Рўйхат ишлатилмайди, тўлиқ гаплар билан ёзинг"))
    if _LABEL_LINE.match(p):
        issues.append(_issue("warning", field, "«Ёрлиқ: матн» кўринишидаги сатр ишлатилмайди"))
    issues += _language_issues(p, route, field)
    return issues


def validate_detailed(detailed: dict, route: Route) -> list[dict]:
    issues: list[dict] = []
    sections = detailed.get("sections") or []
    expected = [k for k, _ in T.SECTIONS[route]]
    got = [s.get("key") for s in sections]
    if got != expected:
        missing = [k for k in expected if k not in got]
        extra = [k for k in got if k not in expected]
        msg = "Бўлимлар тартиби ёки таркиби намунага мос эмас"
        if missing:
            msg += f"; йўқ: {', '.join(T.section_title(route, k) for k in missing)}"
        if extra:
            msg += f"; ортиқча: {', '.join(map(str, extra))}"
        issues.append(_issue("error", "sections", msg))

    passport = detailed.get("passport") or {}
    for key, title in T.PASSPORT[route]:
        if not str(passport.get(key, "")).strip():
            issues.append(_issue("warning", f"passport.{key}", f"Паспортда «{title}» тўлдирилмаган"))
    if route == Route.DRAFT:
        baho = str(passport.get("dastlabki_baho", "")).strip().lower()
        if baho and not any(baho.startswith(a) for a in T.DRAFT_ASSESSMENTS):
            issues.append(_issue("error", "passport.dastlabki_baho", "Дастлабки баҳо: " + ", ".join(T.DRAFT_ASSESSMENTS)))

    all_text = []
    for s in sections:
        key = s.get("key", "?")
        paras = [p for p in (s.get("paragraphs") or []) if p and p.strip()]
        field = f"sections.{key}"
        if not paras:
            issues.append(_issue("error", field, f"«{T.section_title(route, key)}» бўлими бўш"))
            continue
        for p in paras:
            issues += validate_paragraph(p, route, field)
            all_text.append(p)
        if key in T.LEGAL_SECTIONS[route] and not any(_LEGAL_REF.search(p) for p in paras):
            issues.append(
                _issue("warning", field, "Ҳуқуқий даъволар ҳужжатнинг аниқ модда ёки бандига таянмаган")
            )

    if route == Route.DRAFT:
        joined = " ".join(all_text).lower()
        if all_text and not any(m in joined for m in T.DRAFT_MARKERS):
            issues.append(_issue("warning", "sections", "Лойиҳа шарт майлида ёзилиши керак («мумкин», «қабул қилинса»)"))
    return issues


def visible_length(telegram_html: str) -> int:
    return len(re.sub(r"<[^>]+>", "", telegram_html))


def validate_short(short: dict, route: Route, telegram_html: str) -> list[dict]:
    issues: list[dict] = []
    headline = (short.get("headline") or "").strip()
    if not headline:
        issues.append(_issue("error", "short.headline", "Сарлавҳа йўқ"))
    else:
        if len(headline) > T.HEADLINE_MAX_CHARS:
            issues.append(_issue("error", "short.headline", f"Сарлавҳа {len(headline)} белги, {T.HEADLINE_MAX_CHARS} тадан ошмасин"))
        if len(sentences(headline)) > 1:
            issues.append(_issue("error", "short.headline", "Сарлавҳа битта гап бўлсин"))
        if route == Route.DRAFT and not any(m in headline.lower() for m in ("мумкин", "таклиф этилмоқда")):
            issues.append(_issue("error", "short.headline", "Лойиҳа сарлавҳасида «мумкин» ёки «таклиф этилмоқда» бўлиши шарт"))

    questions = T.SHORT_QUESTIONS[route]
    answers = short.get("answers") or []
    if len(answers) != len(questions):
        issues.append(_issue("error", "short.answers", f"Бешта саволга жавоб керак, {len(answers)} та берилган"))

    texts = [headline]
    for i, qa in enumerate(answers[: len(questions)]):
        question, max_sent = questions[i]
        ans = (qa.get("answer") if isinstance(qa, dict) else str(qa)) or ""
        field = f"short.answers.{i}"
        sents = sentences(ans)
        if not sents:
            issues.append(_issue("error", field, f"«{question}» саволига жавоб йўқ"))
            continue
        if len(sents) > max_sent:
            issues.append(_issue("warning", field, f"«{question}»: {max_sent} гапдан ошмасин"))
        for s in sents:
            if word_count(s) > T.SHORT_SENTENCE_MAX_WORDS:
                issues.append(_issue("error", field, f"Гап {word_count(s)} сўз, {T.SHORT_SENTENCE_MAX_WORDS} тадан ошмасин"))
        texts.append(ans)

    for t in texts:
        if _ARTICLE_WORD.search(t):
            issues.append(_issue("error", "short", "Қисқа хулосада модда ёки банд рақами ишлатилмайди"))
            break
    for i, t in enumerate(texts):
        issues += _language_issues(t, route, "short")

    length = visible_length(telegram_html)
    if length > T.SHORT_MAX_CHARS:
        issues.append(_issue("error", "short", f"Telegram матни {length} белги, {T.SHORT_MAX_CHARS} тадан ошмасин"))
    return _dedupe(issues)


def _dedupe(issues: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for i in issues:
        key = (i["level"], i["field"], i["message"])
        if key not in seen:
            seen.add(key)
            out.append(i)
    return out


def has_errors(issues: list[dict]) -> bool:
    return any(i["level"] == "error" for i in issues)
