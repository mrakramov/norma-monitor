"""Evaluation set: does the agent find the right document?

Each item: {"question", "keywords", "expected": ["ПҚ-411"]}. With
`retrieval_only` the stored keywords are used (no API calls, free, good for
CI); otherwise Claude plans the query exactly as in production. The metric
is hit@5: an expected document is among the first five sources.
"""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.ai.answer import plan_query, retrieve
from app.ai.llm import get_llm
from app.ai.schemas import QueryPlanOut


def run_eval(db: Session, path: str, retrieval_only: bool = False, k: int = 5) -> dict:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    llm = None if retrieval_only else get_llm()
    rows = []
    for it in items:
        if retrieval_only:
            plan = QueryPlanOut(keywords=it["keywords"], route="ANY", since_days=None, sector_codes=[])
        else:
            plan = plan_query(db, it["question"], llm)
        hits = retrieve(db, plan, it["question"], [])
        numbers = []
        for h in hits:
            if h.document.number not in numbers:
                numbers.append(h.document.number)
        ok = any(n in numbers[:k] for n in it["expected"])
        rows.append({"question": it["question"], "expected": it["expected"], "got": numbers[:k], "hit": ok})
    hits_count = sum(r["hit"] for r in rows)
    return {"hit_at_5": round(hits_count / max(1, len(rows)), 3), "total": len(rows), "misses": [r for r in rows if not r["hit"]]}
