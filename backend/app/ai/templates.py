"""The four summary templates from "NormaMonitor хулоса намуналари, v2".

Two document routes (adopted act / draft) x two forms (detailed for the
platform / short for Telegram). Keys are stable identifiers used in the
database and the frontend; titles are what readers see.
"""

from __future__ import annotations

from datetime import date

from app.models import Route

SECTIONS: dict[Route, list[tuple[str, str]]] = {
    Route.ADOPTED: [
        ("qisqacha", "Қисқача"),
        ("ozgarish", "Нима ўзгарди: аввал ва энди"),
        ("tatbiq", "Кимга ва қачондан татбиқ этилади"),
        ("majburiyat", "Мажбуриятлар, ҳуқуқлар ва жавобгарлик"),
        ("tasir", "Бизнесга таъсири"),
        ("xavf", "Хавфлар ва ноаниқ жойлар"),
        ("harakat", "Нима қилиш керак"),
        ("gr", "GR учун имконият"),
        ("chegara", "Хулосанинг чегаралари ва кузатув"),
    ],
    Route.DRAFT: [
        ("qisqacha", "Қисқача"),
        ("taklif", "Нима таклиф этилмоқда: амалда ва таклиф"),
        ("sabab", "Нега таклиф этилмоқда"),
        ("tatbiq", "Кимга ва қачондан татбиқ этилиши мумкин"),
        ("tasir", "Қабул қилинса, бизнесга таъсири"),
        ("zaif", "Лойиҳанинг заиф ва ноаниқ жойлари"),
        ("pozitsiya", "Позиция ва таклиф этиладиган ўзгартиришлар"),
        ("harakat", "Ҳозир нима қилиш керак"),
        ("chegara", "Хулосанинг чегаралари ва кейинги босқичлар"),
    ],
}

# Sections whose legal claims must point to an article/item of the act.
LEGAL_SECTIONS: dict[Route, set[str]] = {
    Route.ADOPTED: {"ozgarish", "tatbiq", "majburiyat"},
    Route.DRAFT: {"taklif", "tatbiq"},
}

PASSPORT: dict[Route, list[tuple[str, str]]] = {
    Route.ADOPTED: [
        ("hujjat", "Ҳужжат"),
        ("sana", "Сана"),
        ("kuchga_kirish", "Кучга кириш"),
        ("soha", "Соҳа"),
        ("tasir_darajasi", "Таъсир даражаси"),
        ("manba", "Манба"),
        ("oqilgan_hajm", "Ўқилган ҳажм"),
        ("holat", "Хулоса ҳолати"),
    ],
    Route.DRAFT: [
        ("hujjat", "Ҳужжат"),
        ("ishlab_chiquvchi", "Ишлаб чиқувчи"),
        ("muhokama", "Муҳокама муддати"),
        ("taklif_kuchga_kirish", "Таклиф этилаётган кучга кириш"),
        ("soha", "Соҳа"),
        ("dastlabki_baho", "Дастлабки баҳо"),
        ("manba", "Манба"),
        ("oqilgan_hajm", "Ўқилган ҳажм"),
        ("holat", "Хулоса ҳолати"),
    ],
}

DRAFT_ASSESSMENTS = ["қўллаб-қувватлаш", "шарт билан қўллаб-қувватлаш", "эътироз"]

# Short (Telegram) form: five questions, each with a sentence limit.
SHORT_QUESTIONS: dict[Route, list[tuple[str, int]]] = {
    Route.ADOPTED: [
        ("Нима ўзгарди?", 2),
        ("Кимга тегишли?", 1),
        ("Қачондан?", 2),
        ("Бизнес учун нимани англатади?", 2),
        ("Нима қилиш керак?", 1),
    ],
    Route.DRAFT: [
        ("Нима таклиф этилмоқда?", 2),
        ("Кимга тегишли бўлади?", 1),
        ("Қабул қилинса, бизнес учун нимани англатади?", 2),
        ("Фикрни қачонгача билдириш мумкин?", 1),
        ("Ҳозир нима қилиш керак?", 1),
    ],
}

SHORT_MAX_CHARS = 1000
HEADLINE_MAX_CHARS = 90
SHORT_SENTENCE_MAX_WORDS = 20
PARAGRAPH_MAX_SENTENCES = 3
PARAGRAPH_MAX_CHARS = 480

# Language rules for adopted acts vs drafts (from the platform schema).
FORBIDDEN_IN_ADOPTED = ["таклиф этилмоқда", "лойиҳада назарда тутилган", "қабул қилинса"]
FORBIDDEN_IN_DRAFT = ["қабул қилинди", "жорий этилди", "кучга кирди"]
DRAFT_MARKERS = ["таклиф этилмоқда", "қабул қилинса", "мумкин", "назарда тутилмоқда"]
GENERIC_RATINGS = ["таъсири юқори", "таъсири паст", "юқори таъсир", "паст таъсир"]

_MONTHS = [
    "январь", "февраль", "март", "апрель", "май", "июнь",
    "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь",
]


def uz_date(d: date | None) -> str:
    """2027 йил 1 март"""
    if not d:
        return ""
    return f"{d.year} йил {d.day} {_MONTHS[d.month - 1]}"


def section_title(route: Route, key: str) -> str:
    return dict(SECTIONS[route]).get(key, key)


def status_line(route: Route, kind: str, number: str, doc_date: date | None, authority: str) -> str:
    """Status line of the short form. Built from metadata, never by the model."""
    if route == Route.ADOPTED:
        parts = [p for p in [kind, number, uz_date(doc_date)] if p]
        return "Қабул қилинди. " + ", ".join(parts) + "."
    parts = [p for p in [kind, authority] if p]
    return "Лойиҳа, ҳали қабул қилинмаган. " + ", ".join(parts) + "."
