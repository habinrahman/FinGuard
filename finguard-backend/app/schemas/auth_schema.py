"""Authentication request/response schemas."""

from pydantic import BaseModel, EmailStr

from app.schemas.fields import LoginPassword, RegisterPassword


class RegisterRequest(BaseModel):
    email: EmailStr
    password: RegisterPassword


class LoginRequest(BaseModel):
    email: EmailStr
    password: LoginPassword


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
