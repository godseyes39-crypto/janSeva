from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Citizen, Officer, Role, User
from app.security import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing authentication token")
    payload = decode_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    user = db.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return user


def require_roles(*roles: Role) -> Callable[[User], User]:
    allowed = {role.value for role in roles}

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient permissions")
        return user

    return dependency


def get_current_citizen(
    user: User = Depends(require_roles(Role.CITIZEN)), db: Session = Depends(get_db)
) -> Citizen:
    citizen = db.scalars(select(Citizen).where(Citizen.user_id == user.id)).first()
    if citizen is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Citizen profile not found")
    return citizen


def get_current_officer(
    user: User = Depends(require_roles(Role.OFFICER, Role.DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> Officer:
    officer = db.scalars(select(Officer).where(Officer.user_id == user.id)).first()
    if officer is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Officer profile not found")
    return officer
