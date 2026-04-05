"""Dashboard analytics (requires analytics permission)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.record_schema import (
    CategoryBreakdownResponse,
    DashboardSummary,
    RecentRecordsResponse,
    RecordRead,
)
from app.services import dashboard_service
from app.utils.permissions import ANALYTICS, require_permission

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(ANALYTICS)),
    for_user_id: int | None = Query(None, ge=1),
) -> DashboardSummary:
    data = dashboard_service.summary(db, current_user, for_user_id)
    return DashboardSummary(**data)


@router.get("/category-breakdown", response_model=CategoryBreakdownResponse)
def category_breakdown(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(ANALYTICS)),
    for_user_id: int | None = Query(None, ge=1),
) -> CategoryBreakdownResponse:
    rows = dashboard_service.category_breakdown(db, current_user, for_user_id)
    return CategoryBreakdownResponse(items=rows)


@router.get("/recent", response_model=RecentRecordsResponse)
def recent(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(ANALYTICS)),
    for_user_id: int | None = Query(None, ge=1),
    limit: int = Query(10, ge=1, le=50),
) -> RecentRecordsResponse:
    recs = dashboard_service.recent_records(db, current_user, for_user_id, limit)
    return RecentRecordsResponse(items=[RecordRead.model_validate(r) for r in recs])
