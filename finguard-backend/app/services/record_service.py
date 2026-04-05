"""Financial record business logic."""

import logging
from datetime import date

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.models.enums import RoleEnum, TransactionType
from app.models.financial_record import FinancialRecord
from app.models.user import User
from app.schemas.record_schema import RecordCreate, RecordUpdate

logger = logging.getLogger(__name__)


class InvalidRecordScopeError(Exception):
    """Non-admin attempted to scope queries to another user's records."""


CROSS_USER_SCOPE_MSG = "Only administrators may access another user's records"


def enforce_cross_user_scope(actor: User, owner_user_id: int | None) -> None:
    """Reject non-admins scoping queries to another user's records."""
    if (
        owner_user_id is not None
        and actor.role != RoleEnum.ADMIN
        and owner_user_id != actor.id
    ):
        raise InvalidRecordScopeError(CROSS_USER_SCOPE_MSG)


def _owner_filter(stmt: Select, actor: User, owner_user_id: int | None) -> Select:
    if actor.role == RoleEnum.ADMIN:
        if owner_user_id is not None:
            return stmt.where(FinancialRecord.user_id == owner_user_id)
        return stmt
    return stmt.where(FinancialRecord.user_id == actor.id)


def _active_only(stmt: Select) -> Select:
    return stmt.where(FinancialRecord.is_deleted.is_(False))


def create_record(db: Session, actor: User, data: RecordCreate) -> FinancialRecord:
    rec = FinancialRecord(
        user_id=actor.id,
        amount=data.amount,
        type=data.type,
        category=data.category.strip(),
        date=data.date or date.today(),
        notes=data.notes,
        is_deleted=False,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    logger.info("record_created record_id=%s owner_user_id=%s", rec.id, actor.id)
    return rec


def list_records(
    db: Session,
    actor: User,
    *,
    owner_user_id: int | None,
    type_filter: TransactionType | None,
    category: str | None,
    start_date: date | None,
    end_date: date | None,
    limit: int,
    offset: int,
) -> tuple[list[FinancialRecord], int]:
    if start_date is not None and end_date is not None and start_date > end_date:
        raise ValueError("start_date must be before or equal to end_date")

    enforce_cross_user_scope(actor, owner_user_id)

    base = _active_only(select(FinancialRecord))
    base = _owner_filter(base, actor, owner_user_id)

    if type_filter is not None:
        base = base.where(FinancialRecord.type == type_filter)
    if category is not None:
        base = base.where(FinancialRecord.category == category)
    if start_date is not None:
        base = base.where(FinancialRecord.date >= start_date)
    if end_date is not None:
        base = base.where(FinancialRecord.date <= end_date)

    count_stmt = select(func.count()).select_from(base.subquery())
    total = int(db.execute(count_stmt).scalar_one())

    stmt = base.order_by(FinancialRecord.created_at.desc()).limit(limit).offset(offset)
    items = list(db.execute(stmt).scalars().all())
    return items, total


def get_record(db: Session, actor: User, record_id: int) -> FinancialRecord | None:
    stmt = _active_only(select(FinancialRecord)).where(FinancialRecord.id == record_id)
    stmt = _owner_filter(stmt, actor, None)
    return db.execute(stmt).scalar_one_or_none()


def update_record(
    db: Session,
    actor: User,
    record_id: int,
    data: RecordUpdate,
) -> FinancialRecord | None:
    rec = get_record(db, actor, record_id)
    if rec is None:
        return None
    payload = data.model_dump(exclude_unset=True)
    if not payload:
        raise ValueError("No fields to update")
    if "category" in payload and payload["category"] is not None:
        payload["category"] = str(payload["category"]).strip()
    for key, value in payload.items():
        setattr(rec, key, value)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    logger.debug("record_updated record_id=%s actor_id=%s", record_id, actor.id)
    return rec


def delete_record(db: Session, actor: User, record_id: int) -> bool:
    rec = get_record(db, actor, record_id)
    if rec is None:
        return False
    rec.is_deleted = True
    db.add(rec)
    db.commit()
    logger.debug(
        "record_soft_deleted record_id=%s owner_user_id=%s actor_id=%s",
        record_id,
        rec.user_id,
        actor.id,
    )
    return True
