"""Shared Pydantic field types and validation."""

from typing import Annotated

from pydantic import AfterValidator, Field

# --- Password (register enforces minimum; login only requires non-empty) ---
PASSWORD_MIN_REGISTER = 8
PASSWORD_MAX = 128

RegisterPassword = Annotated[
    str,
    Field(
        min_length=PASSWORD_MIN_REGISTER,
        max_length=PASSWORD_MAX,
        description=f"At least {PASSWORD_MIN_REGISTER} characters",
    ),
]
LoginPassword = Annotated[
    str,
    Field(
        min_length=1,
        max_length=PASSWORD_MAX,
        description="Password",
    ),
]


# --- Money amounts (transaction inputs) ---
_AMOUNT_POSITIVE_MSG = "Amount must be greater than 0"


def _positive_amount(value: float) -> float:
    if value <= 0:
        raise ValueError(_AMOUNT_POSITIVE_MSG)
    return value


def _positive_amount_if_set(value: float | None) -> float | None:
    if value is None:
        return None
    return _positive_amount(value)


AmountPositive = Annotated[float, AfterValidator(_positive_amount)]
AmountPositiveOptional = Annotated[
    float | None, AfterValidator(_positive_amount_if_set)
]


# --- Record text fields ---
CategoryName = Annotated[str, Field(min_length=1, max_length=128)]
CategoryNameOptional = Annotated[
    str | None,
    Field(default=None, min_length=1, max_length=128),
]
NotesOptional = Annotated[str | None, Field(default=None, max_length=2000)]
