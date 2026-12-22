"""lex.uz collector (adopted acts).

NOTE: written against the publicly visible page layout (act text in blocks
with ACT_* classes, "<number>-сон <dd.mm.yyyy>. <title>" in <title>).
Check it against the live site before production and adjust the selectors
in app/text/extract.py if needed. Prefer an official data exchange with the
Ministry of Justice when it becomes available.
"""

from __future__ import annotations

import re
from datetime import date

from app.collectors.base import Collector, split_urls
from app.config import get_settings
from app.models import Route, Source
from app.services.ingest import RawDocument
from app.text.extract import html_has_only_images, html_title, html_to_text

DOC_URL = "https://lex.uz/docs/{id}"

# "&nbsp;808-сон 23.12.2020.&nbsp;Title" -> number, date, title
_TITLE_RE = re.compile(r"^\s*(?P<num>[\w/]+(?:[-–][\w/]+)*?)\s*[-–]?\s*сон\s+(?P<d>\d{2})\.(?P<m>\d{2})\.(?P<y>\d{4})\.?\s*(?P<title>.*)$")

# Number prefixes by kind of act.
_KINDS = [
    (re.compile(r"\bқонуни\b|\bqonuni\b", re.I), "Қонун", "ЎРҚ"),
    (re.compile(r"фармони|farmoni", re.I), "Президент фармони", "ПФ"),
    (re.compile(r"президентининг\s+қарори|prezidentining\s+qarori", re.I), "Президент қарори", "ПҚ"),
    (re.compile(r"вазирлар\s+маҳкамасининг\s+қарори|vazirlar\s+mahkamasining\s+qarori", re.I), "Вазирлар Маҳкамаси қарори", "ВМҚ"),
]


def parse_title(title: str) -> tuple[str, date | None, str]:
    m = _TITLE_RE.match(title)
    if not m:
        return "", None, title.strip()
    try:
        d = date(int(m.group("y")), int(m.group("m")), int(m.group("d")))
    except ValueError:
        d = None
    return m.group("num"), d, m.group("title").strip()


def guess_kind(text_head: str, number: str) -> tuple[str, str]:
    for rx, kind, prefix in _KINDS:
        if rx.search(text_head):
            return kind, (f"{prefix}-{number}" if number and not number.startswith(prefix) else number)
    return "", number


class LexUzCollector(Collector):
    name = "lex.uz"
    link_pattern = re.compile(r"lex\.uz/(?:\w{2}/)?(?:docs|acts)/(?P<id>-?\d+)")

    def discovery_urls(self) -> list[str]:
        return split_urls(get_settings().lex_discovery_urls)

    def fetch(self, external_id: str) -> RawDocument:
        url = DOC_URL.format(id=external_id)
        html = self.get(url).text
        number, d, title = parse_title(html_title(html))
        text = html_to_text(html)
        kind, number = guess_kind(text[:600] + " " + title, number)
        return RawDocument(
            source=Source.LEX,
            external_id=external_id,
            route=Route.ADOPTED,
            url=url,
            title=title,
            kind=kind,
            number=number,
            doc_date=d,
            text="" if html_has_only_images(html) else text,
            needs_ocr=html_has_only_images(html),
        )
