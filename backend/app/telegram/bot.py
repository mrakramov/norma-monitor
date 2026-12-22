"""Telegram bot: the entry point to the Mini App.

    python -m app.telegram.bot        # long polling, no public server needed

- /start    greeting + button that opens the Mini App
- /yangi    latest summaries in the user's sectors
- /obuna    turn notifications on or off
- any text  is a question for the agent (answer with sources)

Notifications about new summaries are sent by the API when an editor
approves a summary (app/telegram/notify.py), not by this process.
"""

from __future__ import annotations

import asyncio
import logging
from html import escape

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatAction, ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from sqlalchemy import select

from app.ai import templates as T
from app.ai.answer import answer_question
from app.ai.llm import AIOutputError, AIUnavailable, get_llm
from app.api.documents import _questions_today
from app.config import get_settings
from app.db import SessionLocal
from app.deps import question_limit
from app.models import DocStatus, Document, User, document_sectors
from app.services.summaries import approved_summary
from app.telegram.initdata import TelegramUser
from app.telegram.links import webapp_doc_url
from app.telegram.users import get_or_create

log = logging.getLogger(__name__)
router = Router()

HELP = (
    "<b>NormaMonitor</b> норматив-ҳуқуқий ҳужжатлар ва лойиҳаларни бизнес тилида тушунтиради.\n\n"
    "• <b>Илова</b> тугмаси: лента, барча хулосалар, соҳаларингиз.\n"
    "• Саволингизни шу ерга ёзинг: ёрдамчи расмий манбадан, банд рақами билан жавоб беради.\n"
    "• Соҳангизда янги ҳужжат ёки лойиҳа чиқса, шу ерга хабар келади.\n\n"
    "/yangi — сўнгги хулосалар\n/obuna — хабарномаларни ёқиш ёки ўчириш\n/yordam — ёрдам"
)


def _tg_user(message: Message) -> TelegramUser:
    u = message.from_user
    return TelegramUser(id=u.id, first_name=u.first_name or "", last_name=u.last_name or "", username=u.username or "")


def app_keyboard(text: str = "Иловани очиш") -> InlineKeyboardMarkup | None:
    url = get_settings().telegram_webapp_url
    if not url:
        return None
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url))]])


# --- Pure helpers (tested without Telegram) ---


def latest_for(db, user: User, limit: int = 5) -> list[Document]:
    stmt = select(Document).where(Document.status == DocStatus.PUBLISHED)
    ids = [s.id for s in user.sectors]
    if ids:
        sub = select(document_sectors.c.document_id).where(document_sectors.c.sector_id.in_(ids))
        stmt = stmt.where(Document.id.in_(sub))
    return list(db.scalars(stmt.order_by(Document.doc_date.desc().nullslast(), Document.id.desc()).limit(limit)))


def format_latest(db, docs: list[Document]) -> str:
    if not docs:
        return "Ҳозирча соҳаларингиз бўйича хулоса йўқ."
    lines = ["<b>Сўнгги хулосалар</b>", ""]
    for i, d in enumerate(docs, start=1):
        s = approved_summary(db, d.id)
        headline = (s.short or {}).get("headline", d.title) if s else d.title
        mark = "Лойиҳа" if d.route.value == "DRAFT" else "Қабул қилинган"
        lines.append(f"{i}. <b>{escape(headline)}</b>\n   {mark} · {escape(d.kind)} {escape(d.number)} · {T.uz_date(d.doc_date)}")
    return "\n".join(lines)


def doc_buttons(doc_ids: list[int]) -> InlineKeyboardMarkup | None:
    row = [
        InlineKeyboardButton(text=str(i), web_app=WebAppInfo(url=webapp_doc_url(doc_id)))
        for i, doc_id in enumerate(doc_ids, start=1)
        if webapp_doc_url(doc_id)
    ]
    return InlineKeyboardMarkup(inline_keyboard=[row]) if row else None


def format_answer(result: dict) -> str:
    text = escape(result["answer"])
    if result["sources"]:
        text += "\n\n<b>Манбалар</b>"
        for src in result["sources"][:5]:
            status = "лойиҳа" if src["route"] == "DRAFT" else "қабул қилинган"
            text += f"\n[{src['n']}] {escape(src['kind'])} {escape(src['number'])} ({status}), {escape(src['label'])}"
    text += "\n\n<i>Бу расмий ҳуқуқий хулоса эмас.</i>"
    return text[:4000]


# --- Handlers ---


@router.message(CommandStart())
async def on_start(message: Message) -> None:
    def work():
        with SessionLocal() as db:
            user, _ = get_or_create(db, _tg_user(message))
            return user.full_name or message.from_user.first_name

    name = await asyncio.to_thread(work)
    await message.answer(f"Салом, {escape(name or '')}!\n\n{HELP}", reply_markup=app_keyboard())


@router.message(Command("yordam", "help"))
async def on_help(message: Message) -> None:
    await message.answer(HELP, reply_markup=app_keyboard())


@router.message(Command("yangi"))
async def on_latest(message: Message) -> None:
    def work():
        with SessionLocal() as db:
            user, _ = get_or_create(db, _tg_user(message))
            docs = latest_for(db, user)
            return format_latest(db, docs), [d.id for d in docs], bool(user.sectors)

    text, ids, has_sectors = await asyncio.to_thread(work)
    if not has_sectors:
        text += "\n\nСоҳаларингизни иловада танланг, шунда фақат сизга тегишлилари келади."
    await message.answer(text, reply_markup=doc_buttons(ids) or app_keyboard())


@router.message(Command("obuna"))
async def on_toggle(message: Message) -> None:
    def work():
        with SessionLocal() as db:
            user, _ = get_or_create(db, _tg_user(message))
            user.notify_telegram = not user.notify_telegram
            db.commit()
            return user.notify_telegram

    on = await asyncio.to_thread(work)
    await message.answer(
        "Хабарномалар ёқилди: соҳангизда янги хулоса чиқса, шу ерга ёзамиз." if on else "Хабарномалар ўчирилди. Қайта ёқиш: /obuna"
    )


@router.message(F.text & ~F.text.startswith("/"))
async def on_question(message: Message) -> None:
    question = message.text.strip()
    if len(question) < 3:
        return
    await message.bot.send_chat_action(message.chat.id, ChatAction.TYPING)

    def work():
        with SessionLocal() as db:
            user, _ = get_or_create(db, _tg_user(message))
            limit = question_limit(user)
            if _questions_today(db, user) >= limit:
                return f"Бугунги савол чегараси ({limit}) тугади. Эртага яна сўранг.", []
            try:
                result = answer_question(db, question[:1000], get_llm(), user=user)
            except (AIUnavailable, AIOutputError):
                return "Ёрдамчи ҳозир ишламаяпти. Бироздан сўнг қайта уриниб кўринг.", []
            return format_answer(result), [s["document_id"] for s in result["sources"][:3]]

    text, ids = await asyncio.to_thread(work)
    await message.answer(text, reply_markup=doc_buttons(ids))


async def setup(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Бошлаш"),
            BotCommand(command="yangi", description="Сўнгги хулосалар"),
            BotCommand(command="obuna", description="Хабарномаларни ёқиш ёки ўчириш"),
            BotCommand(command="yordam", description="Ёрдам"),
        ]
    )
    url = get_settings().telegram_webapp_url
    if url:
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Илова", web_app=WebAppInfo(url=url)))


async def main() -> None:
    s = get_settings()
    if not s.telegram_bot_token:
        raise SystemExit("TELEGRAM_BOT_TOKEN sozlanmagan (.env)")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    bot = Bot(s.telegram_bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    await setup(bot)
    log.info("bot started, Mini App: %s", s.telegram_webapp_url or "(not set)")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
