"""regulation.adliya.uz collector (drafts under public discussion).

NOTE: the portal renders much of its content with JavaScript. This
collector reads what the server returns in HTML; if a project page comes
back without text, upload the draft PDF in the admin panel instead (the
pipeline reads scanned PDFs with Claude). Verify against the live site and
switch to the portal's data API if the Ministry of Justice provides one.
"""

from __future__ import annotations

import re

from app.collectors.base import Collector, split_urls
from app.config import get_settings
from app.models import Route, Source
from app.services.ingest import RawDocument
from app.text.extract import html_title, html_to_text

PROJECT_URL = "https://regulation.adliya.uz/project/{id}"


class RegulationCollector(Collector):
    name = "regulation.adliya.uz"
    link_pattern = re.compile(r"regulation\.adliya\.uz/project/(?P<id>\d+(?:/\d+)?)")

    def discovery_urls(self) -> list[str]:
        return split_urls(get_settings().regulation_discovery_urls)

    def fetch(self, external_id: str) -> RawDocument:
        url = PROJECT_URL.format(id=external_id)
        html = self.get(url).text
        text = html_to_text(html)
        return RawDocument(
            source=Source.REGULATION,
            external_id=external_id,
            route=Route.DRAFT,
            url=url,
            title=html_title(html),
            number=f"ID-{external_id.split('/')[0]}",
            text=text if len(text) > 500 else "",
            needs_ocr=len(text) <= 500,
        )
