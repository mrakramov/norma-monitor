import json
import time

import httpx
import pytest

from app.config import get_settings
from app.models import Sector, User
from app.telegram import initdata
from app.telegram.botapi import BotAPI
from app.telegram.notify import publish_to_telegram
from tests.conftest import DECREE_TEXT, register

TOKEN = "123456:TEST-token"


def signed(user_id=777, start_param="", auth_date=None, token=TOKEN):
    fields = {
        "auth_date": str(auth_date or int(time.time())),
        "query_id": "AAE",
        "user": json.dumps({"id": user_id, "first_name": "Азиз", "last_name": "Раҳимов", "username": "aziz"}, ensure_ascii=False),
    }
    if start_param:
        fields["start_param"] = start_param
    return initdata.sign(fields, token)


@pytest.fixture
def tg_settings(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "telegram_bot_token", TOKEN)
    monkeypatch.setattr(s, "telegram_webapp_url", "https://app.test/tg")
    monkeypatch.setattr(s, "telegram_channel_id", "@normamonitor_test")
    monkeypatch.setattr(s, "telegram_bot_username", "NormaMonitorBot")
    return s


def test_initdata_validation():
    data = initdata.validate(signed(start_param="doc_5"), TOKEN, 3600)
    assert data.user.id == 777 and data.user.full_name == "Азиз Раҳимов" and data.start_param == "doc_5"
    with pytest.raises(initdata.InitDataError):
        initdata.validate(signed(), "999:other-token", 3600)
    with pytest.raises(initdata.InitDataError):
        initdata.validate(signed(auth_date=int(time.time()) - 7200), TOKEN, 3600)
    tampered = signed().replace("777", "778")
    with pytest.raises(initdata.InitDataError):
        initdata.validate(tampered, TOKEN, 3600)


def test_telegram_login_creates_one_account(client, seeded, tg_settings, db):
    r = client.post("/api/auth/telegram", json={"init_data": signed(start_param="doc_3")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user"]["telegram_id"] == 777 and body["user"]["full_name"] == "Азиз Раҳимов"
    assert body["start_param"] == "doc_3"
    again = client.post("/api/auth/telegram", json={"init_data": signed()}).json()
    assert again["user"]["id"] == body["user"]["id"]

    headers = {"Authorization": f"Bearer {body['access_token']}"}
    assert client.get("/api/feed", headers=headers).status_code == 200
    r = client.put("/api/me/notifications", json={"telegram": False}, headers=headers)
    assert r.json()["notify_telegram"] is False

    assert client.post("/api/auth/telegram", json={"init_data": "user=x&hash=abc&auth_date=1"}).status_code == 401


def test_telegram_login_without_token_is_refused(client, seeded):
    assert client.post("/api/auth/telegram", json={"init_data": signed()}).status_code == 401


class Recorder:
    def __init__(self):
        self.calls = []

    def transport(self):
        def handler(request: httpx.Request) -> httpx.Response:
            self.calls.append((request.url.path.rsplit("/", 1)[-1], json.loads(request.content)))
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

        return httpx.MockTransport(handler)


def test_publish_sends_channel_post_and_sector_notifications(seeded, tg_settings, db):
    rec = Recorder()
    api = BotAPI(token=TOKEN, client=httpx.Client(transport=rec.transport()))
    procurement = db.query(Sector).filter_by(code="procurement").one()
    tax = db.query(Sector).filter_by(code="tax").one()
    db.add_all(
        [
            User(email="a@t", password_hash="x", telegram_id=1, sectors=[procurement]),
            User(email="b@t", password_hash="x", telegram_id=2, sectors=[procurement], notify_telegram=False),
            User(email="c@t", password_hash="x", telegram_id=3, sectors=[tax]),
            User(email="d@t", password_hash="x", telegram_id=None, sectors=[procurement]),
        ]
    )
    db.commit()
    from app.models import Document

    doc = db.query(Document).filter_by(number="ПҚ-411").one()
    stats = publish_to_telegram(db, doc.id, api)

    assert stats == {"channel": True, "sent": 1}
    channel, personal = rec.calls
    assert channel[1]["chat_id"] == "@normamonitor_test"
    assert channel[1]["reply_markup"]["inline_keyboard"][0][0]["url"] == f"https://t.me/NormaMonitorBot?startapp=doc_{doc.id}"
    assert personal[1]["chat_id"] == 1
    assert personal[1]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"] == f"https://app.test/tg/hujjat/?id={doc.id}"
    assert "Янги ҳужжат" in personal[1]["text"]


def test_approve_triggers_telegram_publish(client, seeded, fake_llm, monkeypatch):
    called = []
    monkeypatch.setattr("app.telegram.notify.publish_to_telegram", lambda db, doc_id: called.append(doc_id))
    headers, _ = register(client)
    doc_id = client.post("/api/admin/documents", json={"route": "ADOPTED", "text": DECREE_TEXT}, headers=headers).json()["id"]
    sid = client.get("/api/admin/queue", headers=headers).json()[0]["summary_id"]
    assert client.post(f"/api/admin/summaries/{sid}/approve", json={}, headers=headers).status_code == 200
    assert called == [doc_id]


def test_bot_helpers(seeded, db):
    from app.telegram.bot import format_answer, format_latest, latest_for

    user = User(email="e@t", password_hash="x", sectors=[db.query(Sector).filter_by(code="procurement").one()])
    db.add(user)
    db.commit()
    docs = latest_for(db, user)
    assert {d.number for d in docs} >= {"ПҚ-411", "ВМҚ-653"}
    assert "Сўнгги хулосалар" in format_latest(db, docs)
    text = format_answer(
        {"answer": "Жавоб <тест> [1]", "sources": [{"n": 1, "kind": "Президент қарори", "number": "ПҚ-411", "route": "ADOPTED", "label": "5-банд"}]}
    )
    assert "&lt;тест&gt;" in text and "[1] Президент қарори ПҚ-411" in text
