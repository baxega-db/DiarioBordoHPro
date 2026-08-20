import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    hash_password,
    verify_password,
)
from app.db.session import get_db
from app.models.identity import AuditLog, PasswordResetToken, RefreshToken, User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetRequestResponse,
    RefreshRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse

router = APIRouter()


def record_auth_event(db: Session, request: Request, action: str, user_id: int | None, detail: dict | None = None):
    db.add(AuditLog(
        user_id=user_id,
        action=action,
        entity="autenticacao",
        record_id=str(user_id) if user_id else None,
        new_values=detail,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:500],
    ))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        record_auth_event(db, request, "auth.login_failed", user.id if user else None, {"email": payload.email.lower()})
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou senha inválidos")

    access_token = create_access_token(str(user.id))
    refresh_token, token_id, expires_at = create_refresh_token(str(user.id))
    db.add(RefreshToken(
        user_id=user.id,
        token_id=token_id,
        token_hash=hash_token(refresh_token),
        expires_at=expires_at,
    ))
    user.last_login_at = datetime.now(UTC)
    record_auth_event(db, request, "auth.login_success", user.id)
    db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token, "refresh")
        user_id = int(decoded["sub"])
        token_id = decoded["jti"]
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token de renovação inválido")

    stored = db.scalar(select(RefreshToken).where(RefreshToken.token_id == token_id))
    user = db.get(User, user_id)
    now = datetime.now(UTC)
    stored_expires = stored.expires_at.replace(tzinfo=UTC) if stored and stored.expires_at.tzinfo is None else (stored.expires_at if stored else now)
    if (
        stored is None
        or stored.revoked_at is not None
        or stored.token_hash != hash_token(payload.refresh_token)
        or stored_expires <= now
        or user is None
        or not user.is_active
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token de renovação inválido")

    stored.revoked_at = now
    access_token = create_access_token(str(user.id))
    new_refresh, new_id, expires_at = create_refresh_token(str(user.id))
    db.add(RefreshToken(user_id=user.id, token_id=new_id, token_hash=hash_token(new_refresh), expires_at=expires_at))
    db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: LogoutRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token, "refresh")
        stored = db.scalar(select(RefreshToken).where(RefreshToken.token_id == decoded["jti"]))
        if stored and stored.revoked_at is None:
            stored.revoked_at = datetime.now(UTC)
            db.commit()
    except (jwt.InvalidTokenError, KeyError):
        pass


@router.post("/password-reset/request", response_model=PasswordResetRequestResponse, status_code=status.HTTP_202_ACCEPTED)
def request_password_reset(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True)))
    raw_token = None
    if user:
        raw_token = secrets.token_urlsafe(48)
        db.add(PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + timedelta(minutes=30),
        ))
        record_auth_event(db, request, "auth.password_reset_requested", user.id)
        db.commit()

    # A resposta é sempre igual para não revelar se o e-mail está cadastrado.
    return PasswordResetRequestResponse(
        message="Se o e-mail estiver cadastrado, as instruções de recuperação serão enviadas.",
        development_token=raw_token if settings.app_env in {"development", "testing"} else None,
    )


@router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def confirm_password_reset(payload: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)):
    reset = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(payload.token)))
    now = datetime.now(UTC)
    expires_at = reset.expires_at.replace(tzinfo=UTC) if reset and reset.expires_at.tzinfo is None else (reset.expires_at if reset else now)
    if reset is None or reset.used_at is not None or expires_at <= now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Link de recuperação inválido ou expirado")

    user = db.get(User, reset.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Link de recuperação inválido ou expirado")

    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    reset.used_at = now
    record_auth_event(db, request, "auth.password_reset_completed", user.id)
    db.commit()


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
