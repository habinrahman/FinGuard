"""Domain enums stored as PostgreSQL ENUM types."""

import enum


class RoleEnum(str, enum.Enum):
    VIEWER = "VIEWER"
    ANALYST = "ANALYST"
    ADMIN = "ADMIN"


class TransactionType(str, enum.Enum):
    income = "income"
    expense = "expense"
