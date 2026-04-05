"""Consistent HTTP error responses (safe client-facing ``detail`` strings only)."""

from fastapi import HTTPException, status

WWW_AUTHENTICATE_BEARER = {"WWW-Authenticate": "Bearer"}

# Stable messages reused across routes
MSG_EMAIL_CONFLICT = "Email already registered"
MSG_RECORD_NOT_FOUND = "Record not found"
MSG_USER_NOT_FOUND = "User not found"
MSG_INTERNAL_ERROR = "An unexpected error occurred"
MSG_SERVICE_UNAVAILABLE = "Service temporarily unavailable"
MSG_DB_UNAVAILABLE = "Database temporarily unavailable"


def bad_request(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers=WWW_AUTHENTICATE_BEARER,
    )


def forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def not_found(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def conflict(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def internal_error(detail: str = MSG_INTERNAL_ERROR) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=detail,
    )


def service_unavailable(detail: str = MSG_SERVICE_UNAVAILABLE) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=detail,
    )
