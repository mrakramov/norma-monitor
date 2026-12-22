"""Platform accounts for Telegram users (Mini App and bot share them)."""

from __future__ import annotations

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security import hash_password
from app.telegram.initdata import TelegramUser


def telegram_email(tg_id: int) -> str:
    # Placeholder address: the account signs in through Telegram, not by email.
    return f"tg{tg_id}@telegram.normamonitor"


def get_or_create(db: Session, tg: TelegramUser) -> tuple[User, bool]:
    user = db.scalar(select(User).where(User.telegram_id == tg.id))
    created = user is None
    if created:
        user = User(
            email=telegram_email(tg.id),
            password_hash=hash_password(secrets.token_urlsafe(32)),
            full_name=tg.full_name,
            telegram_id=tg.id,
            telegram_username=tg.username,
        )
        db.add(user)
    else:
        # Keep the display name in step with Telegram.
        if tg.full_name and not user.full_name:
            user.full_name = tg.full_name
        user.telegram_username = tg.username or user.telegram_username
    db.commit()
    return user, created
