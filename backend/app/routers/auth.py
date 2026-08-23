from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Citizen, Role, User
from app.schemas import (
    LoginRequest,
    OTPRequest,
    OTPVerifyRequest,
    ProfileUpdate,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserOut,
)
from app.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])

# Demo OTP store. Replace with Redis + a real SMS gateway in production.
_OTP_STORE: dict[str, tuple[str, datetime]] = {}
OTP_TTL_MINUTES = 5


def _tokens(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, str(user.role)),
        refresh_token=create_refresh_token(user.id, str(user.role)),
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    existing = db.scalars(
        select(User).where(
            or_(User.mobile == payload.mobile, User.email == (payload.email or "\x00"))
        )
    ).first()
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "Mobile or email already registered")

    user = User(
        name=payload.name,
        mobile=payload.mobile,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=Role.CITIZEN,
        preferred_language=payload.preferred_language,
    )
    db.add(user)
    db.flush()
    db.add(
        Citizen(
            user_id=user.id,
            address=payload.address,
            district=payload.district,
            city=payload.city,
        )
    )
    db.commit()
    db.refresh(user)
    return _tokens(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalars(
        select(User).where(
            or_(User.mobile == payload.identifier, User.email == payload.identifier)
        )
    ).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account disabled")
    return _tokens(user)


@router.post("/send-otp")
def send_otp(payload: OTPRequest, db: Session = Depends(get_db)) -> dict:
    user = db.scalars(select(User).where(User.mobile == payload.mobile)).first()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mobile number is not registered")
    otp = f"{random.randint(0, 999999):06d}"
    _OTP_STORE[payload.mobile] = (
        otp,
        datetime.now(timezone.utc) + timedelta(minutes=OTP_TTL_MINUTES),
    )
    # A real deployment sends this over SMS; the demo returns it directly.
    return {"message": "OTP generated", "demo_otp": otp, "expires_in_minutes": OTP_TTL_MINUTES}


@router.post("/verify-otp", response_model=TokenResponse)
def verify_otp(payload: OTPVerifyRequest, db: Session = Depends(get_db)) -> TokenResponse:
    entry = _OTP_STORE.get(payload.mobile)
    if entry is None or entry[1] < datetime.now(timezone.utc):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "OTP expired, request a new one")
    if entry[0] != payload.otp:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect OTP")
    _OTP_STORE.pop(payload.mobile, None)
    user = db.scalars(select(User).where(User.mobile == payload.mobile)).first()
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return _tokens(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    if decoded is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    user = db.get(User, decoded["sub"])
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return _tokens(user)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.put("/me", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    if payload.name is not None:
        user.name = payload.name
    if payload.email is not None:
        user.email = payload.email
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language

    citizen = db.scalars(select(Citizen).where(Citizen.user_id == user.id)).first()
    if citizen:
        if payload.address is not None:
            citizen.address = payload.address
        if payload.district is not None:
            citizen.district = payload.district
        if payload.city is not None:
            citizen.city = payload.city
        if payload.pincode is not None:
            citizen.pincode = payload.pincode
    db.commit()
    db.refresh(user)
    return user
