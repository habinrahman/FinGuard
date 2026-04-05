"""Authentication endpoints."""

import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.http_errors import (
    MSG_EMAIL_CONFLICT,
    bad_request,
    conflict,
    internal_error,
    unauthorized,
)
from app.core.security import create_access_token
from app.db.session import get_db
from app.schemas.auth_schema import LoginRequest, RegisterRequest, TokenResponse
from app.schemas.user_schema import UserPublic
from app.services import user_service
from app.services.user_service import EmailAlreadyRegisteredError

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)


def _is_unique_violation(exc: IntegrityError) -> bool:
    orig = exc.orig
    if orig is not None and getattr(orig, "pgcode", None) == "23505":
        return True
    msg = str(exc).lower()
    return "unique" in msg or "duplicate" in msg


@router.post(
    "/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserPublic:
    try:
        user = user_service.create_user(db, payload)
    except EmailAlreadyRegisteredError:
        raise conflict(MSG_EMAIL_CONFLICT)
    except ValueError as e:
        raise bad_request(str(e)) from e
    except IntegrityError as exc:
        db.rollback()
        if _is_unique_violation(exc):
            raise conflict(MSG_EMAIL_CONFLICT)
        logger.exception("Registration failed: database integrity error")
        raise internal_error()
    return UserPublic.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = user_service.authenticate_user(
        db,
        str(payload.email).lower(),
        plain_password=payload.password,
    )
    if user is None:
        raise unauthorized("Invalid email or password")
    if not user.is_active:
        raise unauthorized("Account is inactive")
    user_service.log_successful_login(user.id)
    settings = get_settings()
    token = create_access_token(
        {
            "sub": str(user.id),
            "user_id": user.id,
            "role": user.role.value,
        },
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return TokenResponse(access_token=token)
