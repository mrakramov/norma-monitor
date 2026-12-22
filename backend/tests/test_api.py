from app.models import Plan, User
from tests.conftest import register


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_first_user_is_admin_and_login(client):
    _, admin = register(client)
    assert admin["role"] == "ADMIN"
    _, second = register(client, email="user@test.uz")
    assert second["role"] == "USER" and second["plan"] == "FREE"
    r = client.post("/api/auth/login", json={"email": "USER@test.uz", "password": "password123"})
    assert r.status_code == 200
    assert client.post("/api/auth/login", json={"email": "user@test.uz", "password": "wrong-pass"}).status_code == 401
    assert client.post("/api/auth/register", json={"email": "user@test.uz", "password": "password123"}).status_code == 409


def test_public_documents_and_detail_lock(client, seeded, db):
    page = client.get("/api/documents").json()
    assert page["total"] == 20
    assert page["items"][0]["headline"]
    drafts = client.get("/api/documents", params={"route": "DRAFT"}).json()
    assert drafts["total"] == 10

    doc_id = page["items"][0]["id"]
    anon = client.get(f"/api/documents/{doc_id}").json()
    assert anon["detailed_locked"] and anon["detailed"] is None and anon["short"]["headline"]

    register(client)  # admin
    headers, user = register(client, email="pro@test.uz")
    assert client.get(f"/api/documents/{doc_id}", headers=headers).json()["detailed_locked"]
    u = db.get(User, user["id"])
    u.plan = Plan.PRO
    db.commit()
    detail = client.get(f"/api/documents/{doc_id}", headers=headers).json()
    assert not detail["detailed_locked"] and len(detail["detailed"]["sections"]) == 9


def test_search_finds_both_scripts(client, seeded):
    cyr = client.get("/api/documents", params={"q": "шакар квота"}).json()
    lat = client.get("/api/documents", params={"q": "shakar kvota"}).json()
    assert cyr["items"] and cyr["items"][0]["number"] == "ID-39990"
    assert [i["id"] for i in cyr["items"]] == [i["id"] for i in lat["items"]]


def test_sectors_limit_and_feed(client, seeded):
    register(client)
    headers, _ = register(client, email="free@test.uz")
    sectors = client.get("/api/sectors").json()
    assert len(sectors) == 12
    proc = next(s for s in sectors if s["code"] == "procurement")
    r = client.put("/api/me/sectors", json={"sector_ids": [proc["id"], sectors[0]["id"]]}, headers=headers)
    assert r.status_code == 400  # free plan: one sector
    r = client.put("/api/me/sectors", json={"sector_ids": [proc["id"]]}, headers=headers)
    assert r.status_code == 200 and r.json()["sectors"][0]["code"] == "procurement"
    feed = client.get("/api/feed", headers=headers).json()
    numbers = {i["number"] for i in feed["items"]}
    assert {"ПҚ-411", "ВМҚ-653"} <= numbers and "ID-40060" not in numbers


def test_ask_agent(client, seeded, fake_llm):
    headers, _ = register(client)
    r = client.post("/api/ask", json={"question": "Давлат харидлари экспертизаси қачон?"}, headers=headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["found"] and "[1]" in body["answer"]
    assert body["sources"][0]["number"] in {"ПҚ-411", "ВМҚ-653"}
    assert [c["type"] for c in fake_llm.calls] == ["QueryPlanOut", "AnswerOut"]
    assert client.post(f"/api/ask/{body['id']}/feedback", json={"score": 1}, headers=headers).status_code == 204


def test_ask_not_found_makes_no_answer_call(client, seeded, fake_llm, monkeypatch):
    from app.ai.schemas import QueryPlanOut

    headers, _ = register(client)
    original = fake_llm.parse

    def parse(**kw):
        if kw["output_type"] is QueryPlanOut:
            fake_llm.calls.append({"type": "QueryPlanOut"})
            return QueryPlanOut(keywords=["kosmos", "raketa"], route="ANY", since_days=None, sector_codes=[])
        return original(**kw)

    monkeypatch.setattr(fake_llm, "parse", parse)
    body = client.post("/api/ask", json={"question": "Космос ракеталари ҳақида"}, headers=headers).json()
    assert not body["found"] and body["sources"] == []
    assert [c["type"] for c in fake_llm.calls] == ["QueryPlanOut"]


def test_ask_quota(client, seeded, fake_llm):
    register(client)
    headers, _ = register(client, email="free@test.uz")
    for _ in range(5):
        assert client.post("/api/ask", json={"question": "харидлар экспертизаси"}, headers=headers).status_code == 200
    r = client.post("/api/ask", json={"question": "харидлар экспертизаси"}, headers=headers)
    assert r.status_code == 429
    assert client.post("/api/ask", json={"question": "abc", "deep": True}, headers=headers).status_code in (403, 429)


def test_admin_endpoints_need_editor(client, seeded):
    register(client)
    headers, _ = register(client, email="user@test.uz")
    assert client.get("/api/admin/queue", headers=headers).status_code == 403
    assert client.get("/api/admin/queue").status_code == 401
