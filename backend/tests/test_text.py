from app.collectors.lexuz import guess_kind, parse_title
from app.services.search import build_tsquery
from app.text.chunker import chunk_text
from app.text.extract import html_to_text
from app.text.translit import canonical, cyr_to_lat


def test_canonical_matches_both_scripts():
    assert canonical("Солиқ") == "soliq"
    assert canonical("SOLIQ") == "soliq"
    assert canonical("Ўзбекистон") == canonical("Oʻzbekiston") == canonical("O'zbekiston") == "ozbekiston"
    assert canonical("Ғалла") == canonical("G‘alla") == "galla"


def test_cyr_to_lat_initial_ye_and_digraphs():
    assert cyr_to_lat("Ер") == "Yer"
    assert cyr_to_lat("шакар") == "shakar"
    assert cyr_to_lat("чегара") == "chegara"
    assert cyr_to_lat("келди") == "keldi"


def test_chunker_labels_articles_and_items():
    law = "Қонун\nКириш қисми.\n1-модда. Мақсад\nМатн.\n1. Бу модданинг биринчи қисми.\n2-модда. Ҳуқуқлар\nБошқа матн."
    labels = [c.label for c in chunk_text(law)]
    assert labels == ["кириш", "1-модда", "2-модда"]

    decree = "Қарор қиламан:\n1. Тасдиқлансин.\n2. Белгилансин.\n3. Юклансин."
    assert [c.label for c in chunk_text(decree)] == ["кириш", "1-банд", "2-банд", "3-банд"]


def test_chunker_splits_long_sections():
    long = "1-модда. Узун\n" + "\n".join(["Жуда узун абзац матни. " * 20] * 10)
    chunks = chunk_text(long, max_chars=1000)
    assert len(chunks) > 1
    assert all(len(c.text) <= 1000 for c in chunks)
    assert chunks[1].label.startswith("1-модда (давоми")


def test_tsquery_is_safe():
    q = build_tsquery(["davlat xarid", "Солиқ'); DROP TABLE x;--"])
    assert q == "(davlat:* & xarid:*) | (soliq:* & drop:* & table:*)"
    assert build_tsquery(["!!!"]) == ""


def test_lex_title_and_kind():
    number, d, title = parse_title("\xa0808-сон 23.12.2020.\xa0Очиқ маълумотлар тўғрисида".replace("\xa0", " "))
    assert number == "808" and d.isoformat() == "2020-12-23" and title.startswith("Очиқ")
    assert guess_kind("Вазирлар Маҳкамасининг қарори", "808") == ("Вазирлар Маҳкамаси қарори", "ВМҚ-808")


def test_html_to_text_prefers_act_blocks():
    html = '<html><body><nav>Меню</nav><div class="ACT_TITLE">Қарор</div><div class="ACT_TEXT">1. Тасдиқлансин.</div></body></html>'
    assert html_to_text(html) == "Қарор\n1. Тасдиқлансин."
