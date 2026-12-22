from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import Plan, Role, User
from app.security import decode_token

_bearer = HTTPBearer(auto_error=False)


def optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> User | None:
    if not creds:
        return None
    user_id = decode_token(creds.credentials)
    if user_id is None:
        return None
    user = db.get(User, user_id)
    return user if user and user.is_active else None


def current_user(user: User | None = Depends(optional_user)) -> User:
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Тизимга киринг")
    return user


def editor_user(user: User = Depends(current_user)) -> User:
    if user.role not in (Role.EDITOR, Role.ADMIN):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Фақат муҳаррир учун")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != Role.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Фақат администратор учун")
    return user


def can_read_detailed(user: User | None) -> bool:
    """Detailed summaries: paid plans, editors and admins."""
    if not user:
        return False
    return user.role in (Role.EDITOR, Role.ADMIN) or user.plan in (Plan.PRO, Plan.CORPORATE)


def sector_limit(user: User) -> int:
    s = get_settings()
    if user.role in (Role.EDITOR, Role.ADMIN):
        return s.plan_corporate_sectors
    return {
        Plan.FREE: s.plan_free_sectors,
        Plan.PRO: s.plan_pro_sectors,
        Plan.CORPORATE: s.plan_corporate_sectors,
    }[user.plan]


def question_limit(user: User) -> int:
    s = get_settings()
    if user.role in (Role.EDITOR, Role.ADMIN):
        return s.plan_corporate_questions_per_day
    return {
        Plan.FREE: s.plan_free_questions_per_day,
        Plan.PRO: s.plan_pro_questions_per_day,
        Plan.CORPORATE: s.plan_corporate_questions_per_day,
    }[user.plan]
