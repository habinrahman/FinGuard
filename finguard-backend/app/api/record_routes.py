"""Financial record CRUD."""

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.http_errors import MSG_RECORD_NOT_FOUND, bad_request, not_found
from app.db.session import get_db
from app.models.enums import TransactionType
from app.models.user import User
from app.schemas.record_schema import (
    PaginatedRecords,
    RecordCreate,
    RecordRead,
    RecordUpdate,
)
from app.services import record_service
from app.utils.permissions import DELETE, READ, WRITE, require_permission

router = APIRouter(prefix="/records", tags=["records"])


@router.post("", response_model=RecordRead, status_code=status.HTTP_201_CREATED)
def create_record(
    payload: RecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(WRITE)),
) -> RecordRead:
    rec = record_service.create_record(db, current_user, payload)
    return RecordRead.model_validate(rec)


@router.get("", response_model=PaginatedRecords)
def list_records(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(READ)),
    transaction_type: TransactionType | None = Query(None, alias="type"),
    category: str | None = Query(None, max_length=128),
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    for_user_id: int | None = Query(None, ge=1),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> PaginatedRecords:
    try:
        items, total = record_service.list_records(
            db,
            current_user,
            owner_user_id=for_user_id,
            type_filter=transaction_type,
            category=category,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise bad_request(str(exc)) from exc
    return PaginatedRecords(
        items=[RecordRead.model_validate(r) for r in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.put("/{record_id}", response_model=RecordRead)
def update_record(
    record_id: int,
    payload: RecordUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(WRITE)),
) -> RecordRead:
    try:
        rec = record_service.update_record(db, current_user, record_id, payload)
    except ValueError as exc:
        raise bad_request(str(exc)) from exc
    if rec is None:
        raise not_found(MSG_RECORD_NOT_FOUND)
    return RecordRead.model_validate(rec)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DELETE)),
) -> None:
    ok = record_service.delete_record(db, current_user, record_id)
    if not ok:
        raise not_found(MSG_RECORD_NOT_FOUND)
