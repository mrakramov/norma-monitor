import os

# Tests always use their own database (they drop and recreate its schema).
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://norma:norma@localhost:5432/norma_test"
)
os.environ.setdefault("JWT_SECRET", "test-secret-that-is-long-enough-for-hs256")
os.environ["ANTHROPIC_API_KEY"] = ""  # tests never call the real API
os.environ.setdefault("PUBLIC_SITE_URL", "https://normamonitor.test")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.ai.llm import set_llm  # noqa: E402
from app.ai.schemas import (  # noqa: E402
    AnswerOut,
    ClassifyOut,
    DetailedOut,
    PassportItem,
    QueryPlanOut,
    SectionOut,
    ShortOut,
)
from app.ai import templates as T  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Route  # noqa: E402
from app.seed.seed import seed_documents, seed_sectors  # noqa: E402

GOOD_PARAGRAPH = {
    Route.ADOPTED: "Қарорнинг 5-бандига кўра йирик харидларнинг техник топшириғи Марказда экспертизадан ўтади. "
    "Қоида 2026 йил 15 декабрдан ишлайди.",
    Route.DRAFT: "Лойиҳанинг 3-бандида иссиқхоналарни солиқдан озод қилиш таклиф этилмоқда. "
    "Қабул қилинса, имтиёз 2027 йил 1 январдан ишлаши мумкин.",
}


class FakeLLM:
    """Returns valid canned answers and records every call."""

    def __init__(self):
        self.calls: list[dict] = []
        self.answer_found = True

    def parse(self, *, model, system, content, output_type, max_tokens=4000):
        self.calls.append({"model": model, "type": output_type.__name__, "content": content})
        route = Route.DRAFT if "Бу ЛОЙИҲА" in system else Route.ADOPTED
        if output_type is ClassifyOut:
            return ClassifyOut(
                sector_codes=["procurement"],
                title="Давлат харидлари экспертизаси тўғрисида",
                kind="Президент қарори",
                number="ПҚ-999",
                doc_date="2026-12-03",
                effective="5-бандга кўра 2026 йил 15 декабрдан",
                authority="Ўзбекистон Республикаси Президенти",
                discussion_end=None,
            )
        if output_type is DetailedOut:
            passport = [PassportItem(key=k, value="қиймат") for k, _ in T.PASSPORT[route]]
            if route == Route.DRAFT:
                passport = [p if p.key != "dastlabki_baho" else PassportItem(key=p.key, value="қўллаб-қувватлаш") for p in passport]
            return DetailedOut(
                passport=passport,
                sections=[SectionOut(key=k, paragraphs=[GOOD_PARAGRAPH[route]]) for k, _ in T.SECTIONS[route]],
            )
        if output_type is ShortOut:
            head = (
                "Йирик давлат харидлари 15 декабрдан экспертизадан ўтади"
                if route == Route.ADOPTED
                else "Иссиқхоналар солиқдан озод қилиниши мумкин"
            )
            return ShortOut(
                headline=head,
                answers=[
                    "Йирик харидлар техник топшириғи Марказда текширилади.",
                    "Етказиб берувчилар ва буюртмачиларга тегишли.",
                    "2026 йил 15 декабрдан.",
                    "Харидни тайёрлаш узоқроқ давом этади.",
                    "Шартнома муддатларини қайта ҳисобланг.",
                ],
            )
        if output_type is QueryPlanOut:
            return QueryPlanOut(keywords=["davlat xarid", "ekspertiza"], route="ANY", since_days=None, sector_codes=[])
        if output_type is AnswerOut:
            return AnswerOut(found=self.answer_found, answer="Йирик харидлар экспертизадан ўтади [1].", used_sources=[1])
        raise AssertionError(f"unexpected output type {output_type}")


@pytest.fixture(scope="session", autouse=True)
def schema():
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def clean_db():
    with engine.begin() as conn:
        tables = ", ".join(t.name for t in reversed(Base.metadata.sorted_tables))
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    yield


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


@pytest.fixture
def fake_llm():
    llm = FakeLLM()
    set_llm(llm)
    yield llm
    set_llm(None)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def seeded(db):
    seed_sectors(db)
    seed_documents(db)
    return db


def register(client, email="admin@test.uz", password="password123"):
    r = client.post("/api/auth/register", json={"email": email, "password": password, "full_name": "Test"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, r.json()["user"]


DECREE_TEXT = """Ўзбекистон Республикаси Президентининг қарори
Давлат харидлари экспертизаси тўғрисида
1. Йирик давлат харидларининг техник топшириқлари Марказда экспертизадан ўтказилсин.
2. Экспертиза 2026 йил 15 декабрдан бошлансин.
"""
