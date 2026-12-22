"""Common collector logic: polite HTTP, discovery, storing results."""

from __future__ import annotations

import logging
import re
import time
from abc import ABC, abstractmethod
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.config import get_settings
from app.services.ingest import RawDocument, upsert_document

log = logging.getLogger(__name__)


class Collector(ABC):
    """A source of documents.

    Subclasses define how to find new document ids on listing pages and how
    to turn one document page into a RawDocument.
    """

    name: str = "base"
    link_pattern: re.Pattern[str]

    def __init__(self, client: httpx.Client | None = None):
        s = get_settings()
        self.delay = s.collector_delay_seconds
        self.client = client or httpx.Client(
            headers={"User-Agent": s.collector_user_agent, "Accept-Language": "uz,ru;q=0.8"},
            timeout=30,
            follow_redirects=True,
        )

    def get(self, url: str) -> httpx.Response:
        resp = self.client.get(url)
        resp.raise_for_status()
        if self.delay:
            time.sleep(self.delay)  # be gentle with government sites
        return resp

    @abstractmethod
    def discovery_urls(self) -> list[str]: ...

    @abstractmethod
    def fetch(self, external_id: str) -> RawDocument: ...

    def discover(self) -> list[str]:
        """Collect document ids from the configured listing pages."""
        ids: list[str] = []
        for url in self.discovery_urls():
            try:
                html = self.get(url).text
            except httpx.HTTPError as e:
                log.warning("%s: listing %s failed: %s", self.name, url, e)
                continue
            soup = BeautifulSoup(html, "html.parser")
            for a in soup.find_all("a", href=True):
                m = self.link_pattern.search(urljoin(url, a["href"]))
                if m and m.group("id") not in ids:
                    ids.append(m.group("id"))
        return ids

    def run(self, db: Session, ids: list[str] | None = None, limit: int = 50) -> dict:
        """Fetch new or changed documents and store them. Returns counters."""
        ids = ids if ids is not None else self.discover()
        stats = {"found": len(ids), "new_or_changed": 0, "unchanged": 0, "failed": 0}
        for ext_id in ids[:limit]:
            try:
                raw = self.fetch(ext_id)
                _doc, changed = upsert_document(db, raw)
                db.commit()
                stats["new_or_changed" if changed else "unchanged"] += 1
            except Exception as e:  # one bad page must not stop the run
                db.rollback()
                stats["failed"] += 1
                log.warning("%s: document %s failed: %s", self.name, ext_id, e)
        log.info("%s collector: %s", self.name, stats)
        return stats


def split_urls(value: str) -> list[str]:
    return [u.strip() for u in value.split(",") if u.strip()]
