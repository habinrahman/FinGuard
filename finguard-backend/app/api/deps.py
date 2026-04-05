"""FastAPI dependencies: authentication and DB session."""

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.http_errors import unauthorized
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.services import user_service

security = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise unauthorized("Not authenticated")

    try:
        payload = decode_token(credentials.credentials.strip())
    except ValueError:
        raise unauthorized("Invalid or expired token") from None

    sub = payload.get("sub")
    if sub is None:
        raise unauthorized("Invalid token payload")

    try:
        user_id = int(sub)
    except (TypeError, ValueError):
        raise unauthorized("Invalid token payload") from None

    user = user_service.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        raise unauthorized("User not found or inactive")

    return user
