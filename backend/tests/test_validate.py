from app.ai import templates as T
from app.ai.telegram import render
from app.ai.validate import has_errors, sentences, validate_detailed, validate_short
from app.models import Route


def short(route, headline, answers):
    s = {
        "headline": headline,
        "status_line": "Қабул қилинди.",
        "answers": [{"question": q, "answer": a} for (q, _), a in zip(T.SHORT_QUESTIONS[route], answers)],
    }
    return s, render(s, route, "https://lex.uz/docs/-1", "https://site/hujjat/1")


GOOD = ["Харидлар экспертизадан ўтади.", "Буюртмачиларга тегишли.", "2026 йил 15 декабрдан.", "Тайёрлаш узоқроқ давом этади.", "Муддатни қайта ҳисобланг."]


def test_sentences_split():
    assert len(sentences("Биринчи гап. Иккинчи гап! «Учинчи» гап?")) == 3
    assert len(sentences("Сумма 1.5 млн сўм.")) == 1


def test_good_short_passes():
    s, tg = short(Route.ADOPTED, "Йирик харидлар экспертизадан ўтади", GOOD)
    assert not has_errors(validate_short(s, Route.ADOPTED, tg))


def test_short_rules():
    long_sentence = " ".join(["сўз"] * 21) + "."
    s, tg = short(Route.ADOPTED, "Сарлавҳа", [long_sentence] + GOOD[1:])
    assert any("21 сўз" in i["message"] for i in validate_short(s, Route.ADOPTED, tg))

    s, tg = short(Route.ADOPTED, "Сарлавҳа", ["Қарорнинг 5-бандига кўра ўзгарди."] + GOOD[1:])
    assert any("модда ёки банд" in i["message"] for i in validate_short(s, Route.ADOPTED, tg))

    s, tg = short(Route.DRAFT, "Иссиқхоналар солиқдан озод қилинади", GOOD)
    assert any("мумкин" in i["message"] for i in validate_short(s, Route.DRAFT, tg))

    s, tg = short(Route.ADOPTED, "Х" * 95, GOOD)
    assert any("95 белги" in i["message"] for i in validate_short(s, Route.ADOPTED, tg))


def detailed(route, paragraph):
    return {
        "passport": {k: "x" for k, _ in T.PASSPORT[route]},
        "sections": [{"key": k, "title": t, "paragraphs": [paragraph]} for k, t in T.SECTIONS[route]],
    }


def test_detailed_rules():
    ok = "Қарорнинг 5-бандига кўра экспертиза мажбурий. Қоида декабрдан ишлайди."
    assert not has_errors(validate_detailed(detailed(Route.ADOPTED, ok), Route.ADOPTED))

    four = "Бир. Икки. Уч. Тўрт."
    assert any("4 гап" in i["message"] for i in validate_detailed(detailed(Route.ADOPTED, four), Route.ADOPTED))

    as_list = "- биринчи банд"
    assert any("Рўйхат" in i["message"] for i in validate_detailed(detailed(Route.ADOPTED, as_list), Route.ADOPTED))

    draft_as_adopted = "Лойиҳанинг 3-бандига кўра норма қабул қилинди."
    issues = validate_detailed(detailed(Route.DRAFT, draft_as_adopted), Route.DRAFT)
    assert any("қабул қилинган ҳужжат тилида" in i["message"] for i in issues)

    missing = detailed(Route.ADOPTED, ok)
    missing["sections"] = missing["sections"][:-1]
    assert any("йўқ" in i["message"] for i in validate_detailed(missing, Route.ADOPTED))
