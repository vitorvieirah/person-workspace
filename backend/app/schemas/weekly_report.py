from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.weekly_report import WeeklyReportMood, WeeklyReportStatus
from app.schemas.productivity import ProductivityHistoryRow


def _serialize_money(value: Decimal | str) -> str:
    return f"{Decimal(str(value)):.2f}"


class WeeklyReportListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    week_start_date: date
    week_end_date: date
    status: WeeklyReportStatus
    mood: Optional[WeeklyReportMood] = None
    created_at: datetime
    finalized_at: Optional[datetime] = None


class WeeklyReportEnsureResponse(BaseModel):
    created_count: int
    created_report_ids: list[int]


class WeeklyReportSubjectiveUpdate(BaseModel):
    mood: Optional[WeeklyReportMood] = None
    general_summary: Optional[str] = Field(None, max_length=4000)


class WeeklyReportFinalizeRequest(BaseModel):
    mood: Optional[WeeklyReportMood] = None
    general_summary: Optional[str] = Field(None, max_length=4000)


class WeeklyReportFinancialExpenseItem(BaseModel):
    source_type: str
    event_date: date
    description: str
    amount: str
    category_name: Optional[str] = None


class WeeklyReportFinancialCategoryItem(BaseModel):
    category_name: str
    amount: str


class WeeklyReportFinancialSection(BaseModel):
    total_spent: str
    expense_count: int
    expenses: list[WeeklyReportFinancialExpenseItem]
    category_breakdown: list[WeeklyReportFinancialCategoryItem]


class WeeklyReportDietDay(BaseModel):
    target_date: date
    weekday_label: str
    completed: bool


class WeeklyReportDietSection(BaseModel):
    days: list[WeeklyReportDietDay]
    completed_days: int
    missed_days: int
    completion_percentage: float


class WeeklyReportProductivitySection(BaseModel):
    realized_points: int
    target_points: int
    target_percentage: float
    daily_rows: list[ProductivityHistoryRow]


class WeeklyReportSnapshot(BaseModel):
    productivity: WeeklyReportProductivitySection
    financial: WeeklyReportFinancialSection
    diet: WeeklyReportDietSection


class WeeklyReportDetail(BaseModel):
    id: int
    week_start_date: date
    week_end_date: date
    status: WeeklyReportStatus
    mood: Optional[WeeklyReportMood] = None
    general_summary: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    finalized_at: Optional[datetime] = None
    is_read_only: bool
    uses_snapshot: bool
    productivity: WeeklyReportProductivitySection
    financial: WeeklyReportFinancialSection
    diet: WeeklyReportDietSection


def financial_expense_item(
    *,
    source_type: str,
    event_date: date,
    description: str,
    amount: Decimal | str,
    category_name: str | None = None,
) -> WeeklyReportFinancialExpenseItem:
    return WeeklyReportFinancialExpenseItem(
        source_type=source_type,
        event_date=event_date,
        description=description,
        amount=_serialize_money(amount),
        category_name=category_name,
    )


def financial_category_item(
    *,
    category_name: str,
    amount: Decimal | str,
) -> WeeklyReportFinancialCategoryItem:
    return WeeklyReportFinancialCategoryItem(
        category_name=category_name,
        amount=_serialize_money(amount),
    )

