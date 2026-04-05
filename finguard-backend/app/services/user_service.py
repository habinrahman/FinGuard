"""User registration, authentication, and admin queries."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.enums import RoleEnum
from app.models.user import User
from app.schemas.auth_schema import RegisterRequest

logger = logging.getLogger(__name__)


class EmailAlreadyRegisteredError(Exception):
    """Raised when registration targets an email that already exists."""


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email)
    return db.execute(stmt).scalar_one_or_none()


def create_user(
    db: Session, data: RegisterRequest, role: RoleEnum = RoleEnum.VIEWER
) -> User:
    email = str(data.email).lower()
    if get_user_by_email(db, email) is not None:
        raise EmailAlreadyRegisteredError()
    plain_password = data.password
    password_hash = hash_password(plain_password)
    user = User(
        email=email,
        password_hash=password_hash,
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("user_registered user_id=%s email=%s", user.id, user.email)
    return user


def authenticate_user(db: Session, email: str, plain_password: str) -> User | None:
    user = get_user_by_email(db, str(email).lower())
    if user is None:
        return None
    if not verify_password(plain_password, user.password_hash):
        return None
    return user


def log_successful_login(user_id: int) -> None:
    logger.info("user_login user_id=%s", user_id)


def list_users(db: Session) -> list[User]:
    stmt = select(User).order_by(User.id)
    return list(db.execute(stmt).scalars().all())


def update_user_role(db: Session, user: User, role: RoleEnum) -> User:
    user.role = role
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
