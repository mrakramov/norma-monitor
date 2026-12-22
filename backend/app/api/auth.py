from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import can_read_detailed, current_user, sector_limit
from app.models import Role, Sector, User
from app.config import get_settings
from app.schemas import LoginIn, NotificationsIn, RegisterIn, SectorsIn, TelegramAuthIn, TokenOut, UserOut
from app.telegram import initdata
from app.telegram.users import get_or_create
from app.security import create_token, hash_password, verify_password

router = APIRouter(tags=["auth"])


def user_out(user: User) -> UserOut:
    out = UserOut.model_validate(user)
    out.sector_limit = sector_limit(user)
    out.can_read_detailed = can_read_detailed(user)
    return out


@router.post("/auth/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Бу почта билан ҳисоб мавжуд")
    # The very first account becomes the administrator.
    first = db.scalar(select(func.count()).select_from(User)) == 0
    user = User(
        email=email,
        password_hash=hash_password(body.password),
        full_name=body.full_name,
        organization=body.organization,
        role=Role.ADMIN if first else Role.USER,
    )
    db.add(user)
    db.commit()
    return TokenOut(access_token=create_token(user.id), user=user_out(user))


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not user or not verify_password(body.password, user.password_hash) or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Почта ёки парол нотўғри")
    return TokenOut(access_token=create_token(user.id), user=user_out(user))


@router.post("/auth/telegram", response_model=TokenOut)
def telegram_login(body: TelegramAuthIn, db: Session = Depends(get_db)):
    """Mini App sign-in: Telegram signs `initData` with the bot token."""
    s = get_settings()
    try:
        data = initdata.validate(body.init_data, s.telegram_bot_token, s.telegram_auth_max_age)
    except initdata.InitDataError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Telegram маълумоти тасдиқланмади: {e}")
    user, _ = get_or_create(db, data.user)
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ҳисоб блокланган")
    return TokenOut(access_token=create_token(user.id), user=user_out(user), start_param=data.start_param)


@router.put("/me/notifications", response_model=UserOut)
def set_notifications(body: NotificationsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user = db.merge(user)
    user.notify_telegram = body.telegram
    db.commit()
    return user_out(user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.put("/me/sectors", response_model=UserOut)
def set_sectors(body: SectorsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ids = list(dict.fromkeys(body.sector_ids))
    limit = sector_limit(user)
    if len(ids) > limit:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Тарифингиз бўйича {limit} тагача соҳа танлаш мумкин")
    sectors = db.scalars(select(Sector).where(Sector.id.in_(ids))).all() if ids else []
    if len(sectors) != len(ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Нотўғри соҳа")
    user = db.merge(user)
    user.sectors = list(sectors)
    db.commit()
    return user_out(user)
