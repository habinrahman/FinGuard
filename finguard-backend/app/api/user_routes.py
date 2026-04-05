"""User profile and admin user management."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.http_errors import MSG_USER_NOT_FOUND, not_found
from app.db.session import get_db
from app.models.user import User
from app.schemas.user_schema import UserPublic, UserUpdateRole
from app.services import user_service
from app.utils.permissions import MANAGE_USERS, READ, require_permission

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
def read_me(current_user: User = Depends(require_permission(READ))) -> UserPublic:
    return UserPublic.model_validate(current_user)


@router.get("", response_model=list[UserPublic])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(MANAGE_USERS)),
) -> list[UserPublic]:
    users = user_service.list_users(db)
    return [UserPublic.model_validate(u) for u in users]


@router.patch("/{user_id}/role", response_model=UserPublic)
def update_role(
    user_id: int,
    payload: UserUpdateRole,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(MANAGE_USERS)),
) -> UserPublic:
    user = user_service.get_user_by_id(db, user_id)
    if user is None:
        raise not_found(MSG_USER_NOT_FOUND)
    user = user_service.update_user_role(db, user, payload.role)
    return UserPublic.model_validate(user)
