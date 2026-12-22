"""Shapes of Claude's JSON answers (structured outputs)."""

from typing import Literal

from pydantic import BaseModel, Field


class ClassifyOut(BaseModel):
    sector_codes: list[str] = Field(description="1-3 соҳа коди, рўйхатдагилардан")
    title: str = Field(description="Ҳужжатнинг расмий номи")
    kind: str = Field(description="Ҳужжат тури, масалан «Президент қарори»")
    number: str = Field(description="Ҳужжат рақами, масалан «ПҚ-411»; бўлмаса бўш")
    doc_date: str | None = Field(description="Қабул қилинган ёки эълон қилинган сана, YYYY-MM-DD")
    effective: str = Field(description="Кучга кириш санаси ёки тартиби, матндаги банд билан")
    authority: str = Field(description="Қабул қилган орган ёки лойиҳани ишлаб чиқувчи")
    discussion_end: str | None = Field(description="Лойиҳа муҳокамаси тугайдиган сана, YYYY-MM-DD")


class PassportItem(BaseModel):
    key: str
    value: str


class SectionOut(BaseModel):
    key: str
    paragraphs: list[str]


class DetailedOut(BaseModel):
    passport: list[PassportItem]
    sections: list[SectionOut]


class ShortOut(BaseModel):
    headline: str = Field(description="Битта гап, 90 белгигача")
    answers: list[str] = Field(description="Бешта саволга жавоб, саволлар тартибида")


class QueryPlanOut(BaseModel):
    keywords: list[str] = Field(description="Қидирув учун 3-10 та калит сўз ёки сўз ўзаги")
    route: Literal["ADOPTED", "DRAFT", "ANY"]
    since_days: int | None = Field(description="Фақат охирги N кун; кўрсатилмаган бўлса null")
    sector_codes: list[str]


class AnswerOut(BaseModel):
    found: bool
    answer: str
    used_sources: list[int] = Field(description="Жавобда фойдаланилган манбалар рақамлари")


class OcrOut(BaseModel):
    text: str
