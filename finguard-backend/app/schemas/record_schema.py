"""Financial record schemas."""

from datetime import date as Date
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import TransactionType
from app.schemas.fields import (
    AmountPositive,
    AmountPositiveOptional,
    CategoryName,
    CategoryNameOptional,
    NotesOptional,
)


class RecordCreate(BaseModel):
    amount: AmountPositive
    type: TransactionType
    category: CategoryName
    date: Date | None = None
    notes: NotesOptional = None


class RecordUpdate(BaseModel):
    amount: AmountPositiveOptional = None
    type: TransactionType | None = None
    category: CategoryNameOptional = None
    date: Date | None = None
    notes: NotesOptional = None


class RecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    amount: float
    type: TransactionType
    category: str
    date: Date
    notes: str | None
    created_at: datetime


class PaginatedRecords(BaseModel):
    items: list[RecordRead]
    total: int
    limit: int
    offset: int


class DashboardSummary(BaseModel):
    total_income: float
    total_expense: float
    net_balance: float


class CategoryBreakdownItem(BaseModel):
    category: str
    total_amount: float


class CategoryBreakdownResponse(BaseModel):
    items: list[CategoryBreakdownItem]


class RecentRecordsResponse(BaseModel):
    items: list[RecordRead]
