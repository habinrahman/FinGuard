"""Aggregations for dashboard endpoints."""

from typing import Any

from sqlalchemy import func, select, true
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.models.enums import RoleEnum, TransactionType
from app.models.financial_record import FinancialRecord
from app.models.user import User
from app.services.record_service import enforce_cross_user_scope


def _scope_where(actor: User, owner_user_id: int | None) -> ColumnElement[Any]:
    if actor.role == RoleEnum.ADMIN:
        if owner_user_id is not None:
            return FinancialRecord.user_id == owner_user_id
        return true()
    return FinancialRecord.user_id == actor.id


def _where_active(
    actor: User,
    owner_user_id: int | None,
) -> tuple[ColumnElement[Any], ColumnElement[bool]]:
    """Scope + non-deleted rows, after validating cross-user access."""
    enforce_cross_user_scope(actor, owner_user_id)
    scope = _scope_where(actor, owner_user_id)
    active = FinancialRecord.is_deleted.is_(False)
    return scope, active


def summary(db: Session, actor: User, owner_user_id: int | None) -> dict[str, float]:
    """One aggregate query: income sum, expense sum (active rows in scope)."""
    scope, active = _where_active(actor, owner_user_id)
    income_sum = func.sum(FinancialRecord.amount).filter(
        FinancialRecord.type == TransactionType.income,
    )
    expense_sum = func.sum(FinancialRecord.amount).filter(
        FinancialRecord.type == TransactionType.expense,
    )
    row = db.execute(
        select(
            func.coalesce(income_sum, 0.0),
            func.coalesce(expense_sum, 0.0),
        ).where(scope, active),
    ).one()
    total_income = float(row[0])
    total_expense = float(row[1])
    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "net_balance": total_income - total_expense,
    }


def category_breakdown(
    db: Session,
    actor: User,
    owner_user_id: int | None,
) -> list[dict[str, object]]:
    """Expenses only, grouped by category (typical spending breakdown)."""
    scope, active = _where_active(actor, owner_user_id)
    expense_total = func.sum(FinancialRecord.amount).filter(
        FinancialRecord.type == TransactionType.expense,
    )
    stmt = (
        select(FinancialRecord.category, func.coalesce(expense_total, 0.0))
        .where(scope, active)
        .group_by(FinancialRecord.category)
        .having(expense_total > 0)
        .order_by(FinancialRecord.category)
    )
    rows = db.execute(stmt).all()
    return [{"category": r[0], "total_amount": float(r[1])} for r in rows]


def recent_records(
    db: Session,
    actor: User,
    owner_user_id: int | None,
    limit: int,
) -> list[FinancialRecord]:
    scope, active = _where_active(actor, owner_user_id)
    stmt = (
        select(FinancialRecord)
        .where(scope, active)
        .order_by(FinancialRecord.created_at.desc())
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())
