"""End to end: manual upload -> Claude draft -> editor review -> published."""

from app.models import DocStatus, Document, Summary
from tests.conftest import register

DECREE = """Ўзбекистон Республикаси Президентининг қарори
Давлат харидлари экспертизаси тўғрисида
1. Йирик давлат харидларининг техник топшириқлари Марказда экспертизадан ўтказилсин.
2. Экспертиза 2026 йил 15 декабрдан бошлансин.
3. Марказ хулосаси кейинги текширувларда асос сифатида ҳисобга олинсин.
"""


def test_manual_document_flow(client, seeded, fake_llm, db):
    headers, _ = register(client)  # first user = admin (also editor)
    r = client.post(
        "/api/admin/documents",
        json={"route": "ADOPTED", "url": "https://lex.uz/docs/-999", "text": DECREE},
        headers=headers,
    )
    assert r.status_code == 201, r.text
    doc_id = r.json()["id"]

    # The background task already ran inside the test client.
    doc = db.get(Document, doc_id)
    db.refresh(doc)
    assert doc.status == DocStatus.SUMMARIZED, doc.error
    assert doc.number == "ПҚ-999" and [s.code for s in doc.sectors] == ["procurement"]
    assert [c["type"] for c in fake_llm.calls] == ["ClassifyOut", "DetailedOut", "ShortOut"]

    queue = client.get("/api/admin/queue", headers=headers).json()
    assert len(queue) == 1 and queue[0]["errors"] == 0
    sid = queue[0]["summary_id"]

    detail = client.get(f"/api/admin/summaries/{sid}", headers=headers).json()
    assert detail["summary"]["short"]["status_line"].startswith("Қабул қилинди")
    assert "<b>" in detail["summary"]["telegram_text"]

    # Not public before approval.
    assert client.get(f"/api/documents/{doc_id}").status_code == 404

    # An edit that breaks a rule shows up as an error and blocks approval.
    short = detail["summary"]["short"]
    short["headline"] = "Ж" * 120
    r = client.put(f"/api/admin/summaries/{sid}", json={"short": short}, headers=headers)
    assert any(i["level"] == "error" for i in r.json()["issues"])
    assert client.post(f"/api/admin/summaries/{sid}/approve", json={}, headers=headers).status_code == 422

    short["headline"] = "Йирик давлат харидлари 15 декабрдан экспертизадан ўтади"
    r = client.put(f"/api/admin/summaries/{sid}", json={"short": short}, headers=headers)
    assert not any(i["level"] == "error" for i in r.json()["issues"])
    r = client.post(f"/api/admin/summaries/{sid}/approve", json={}, headers=headers)
    assert r.status_code == 200 and r.json()["status"] == "APPROVED"

    public = client.get(f"/api/documents/{doc_id}").json()
    assert public["short"]["headline"].startswith("Йирик")
    found = client.get("/api/documents", params={"q": "texnik topshiriq ekspertiza"}).json()
    assert doc_id in [i["id"] for i in found["items"]]


def test_regenerate_replaces_draft(client, seeded, fake_llm, db):
    headers, _ = register(client)
    doc_id = client.post("/api/admin/documents", json={"route": "DRAFT", "text": DECREE}, headers=headers).json()["id"]
    first = client.get("/api/admin/queue", headers=headers).json()[0]["summary_id"]
    r = client.post(f"/api/admin/documents/{doc_id}/process", json={"instructions": "Қисқароқ ёз"}, headers=headers)
    assert r.status_code == 202
    queue = client.get("/api/admin/queue", headers=headers).json()
    assert len(queue) == 1 and queue[0]["summary_id"] != first
    assert db.get(Summary, first).status.value == "SUPERSEDED"
    assert "МУҲАРРИР КЎРСАТМАСИ: Қисқароқ ёз" in fake_llm.calls[-2]["content"]


def test_ai_unavailable_marks_failed(client, seeded, db):
    from app.ai.llm import set_llm

    set_llm(None)  # no API key in tests -> AIUnavailable
    headers, _ = register(client)
    doc_id = client.post("/api/admin/documents", json={"route": "ADOPTED", "text": DECREE}, headers=headers).json()["id"]
    doc = db.get(Document, doc_id)
    db.refresh(doc)
    assert doc.status == DocStatus.FAILED and "ANTHROPIC_API_KEY" in doc.error


def test_reject(client, seeded, fake_llm):
    headers, _ = register(client)
    client.post("/api/admin/documents", json={"route": "ADOPTED", "text": DECREE}, headers=headers)
    sid = client.get("/api/admin/queue", headers=headers).json()[0]["summary_id"]
    r = client.post(f"/api/admin/summaries/{sid}/reject", json={"reason": "Факт хато"}, headers=headers)
    assert r.json()["status"] == "REJECTED"
    assert client.get("/api/admin/queue", headers=headers).json() == []
