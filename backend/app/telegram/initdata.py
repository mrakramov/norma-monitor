"""Validate the `initData` string Telegram gives a Mini App.

https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
secret = HMAC_SHA256(key="WebAppData", msg=bot_token)
hash   = hex(HMAC_SHA256(key=secret, msg=data_check_string))
where data_check_string is every field except `hash`, sorted, as "key=value"
lines joined with "\\n".
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl


class InitDataError(ValueError):
    pass


@dataclass
class TelegramUser:
    id: int
    first_name: str = ""
    last_name: str = ""
    username: str = ""
    language_code: str = ""

    @property
    def full_name(self) -> str:
        return " ".join(p for p in (self.first_name, self.last_name) if p).strip()


@dataclass
class InitData:
    user: TelegramUser
    auth_date: int
    start_param: str = ""


def _secret(bot_token: str) -> bytes:
    return hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()


def sign(fields: dict[str, str], bot_token: str) -> str:
    """Build a signed initData string (used by tests and local development)."""
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    digest = hmac.new(_secret(bot_token), check.encode(), hashlib.sha256).hexdigest()
    from urllib.parse import urlencode

    return urlencode({**fields, "hash": digest})


def validate(init_data: str, bot_token: str, max_age: int, now: float | None = None) -> InitData:
    if not bot_token:
        raise InitDataError("TELEGRAM_BOT_TOKEN sozlanmagan")
    fields = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=False))
    received = fields.pop("hash", "")  # every other field, `signature` included, is checked
    if not received:
        raise InitDataError("hash yo'q")
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    expected = hmac.new(_secret(bot_token), check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received):
        raise InitDataError("imzo noto'g'ri")

    try:
        auth_date = int(fields.get("auth_date", "0"))
    except ValueError as e:
        raise InitDataError("auth_date noto'g'ri") from e
    if max_age and (now or time.time()) - auth_date > max_age:
        raise InitDataError("ma'lumot eskirgan, Mini App'ni qayta oching")

    try:
        raw_user = json.loads(fields.get("user", ""))
        user = TelegramUser(
            id=int(raw_user["id"]),
            first_name=raw_user.get("first_name", ""),
            last_name=raw_user.get("last_name", ""),
            username=raw_user.get("username", ""),
            language_code=raw_user.get("language_code", ""),
        )
    except (ValueError, KeyError, TypeError) as e:
        raise InitDataError("user maydoni noto'g'ri") from e
    return InitData(user=user, auth_date=auth_date, start_param=fields.get("start_param", ""))
