"""User schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.models.enums import RoleEnum


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    role: RoleEnum
    is_active: bool
    created_at: datetime


class UserUpdateRole(BaseModel):
    role: RoleEnum
