from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.productivity import (
    TASK_SCORE_POINTS,
    TaskClassification,
    TaskScore,
    TaskStatus,
    TaskWeekday,
    total_task_points,
)


def _safe_percentage(realized: int, target: int) -> float:
    if target <= 0:
        return 0.0
    return round((realized / target) * 100, 2)


class ProductivityTaskBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    classification: TaskClassification
    weekday: TaskWeekday
    mental_effort: TaskScore
    time_requirement: TaskScore
    impact: TaskScore
    start_date: date
    notes: Optional[str] = Field(None, max_length=500)


class ProductivityTaskCreate(ProductivityTaskBase):
    pass


class ProductivityTaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    classification: Optional[TaskClassification] = None
    weekday: Optional[TaskWeekday] = None
    mental_effort: Optional[TaskScore] = None
    time_requirement: Optional[TaskScore] = None
    impact: Optional[TaskScore] = None
    start_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class ProductivityTaskRead(ProductivityTaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    occurrence_date: Optional[date] = None
    status: Optional[TaskStatus] = None
    completed_at: Optional[datetime] = None
    points: int
    created_at: datetime
    updated_at: datetime


class TaskStatusChangeResponse(ProductivityTaskRead):
    status: TaskStatus
    occurrence_date: date


class DailyTargetBase(BaseModel):
    target_points: int = Field(..., ge=0, le=1000)
    notes: Optional[str] = Field(None, max_length=500)


class DailyTargetUpsert(DailyTargetBase):
    pass


class DailyTargetRead(DailyTargetBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_date: date
    created_at: datetime
    updated_at: datetime


class ProductivityBreakdownItem(BaseModel):
    key: str
    label: str
    task_count: int
    completed_task_count: int
    pending_task_count: int
    total_points: int
    realized_points: int
    percentage_of_realized_points: float


class ProductivityDaySummary(BaseModel):
    target_date: date
    target_points: int
    realized_points: int
    target_percentage: float
    planned_task_count: int
    completed_task_count: int
    pending_task_count: int
    classification_points: list[ProductivityBreakdownItem]
    mental_effort_points: list[ProductivityBreakdownItem]
    time_points: list[ProductivityBreakdownItem]
    impact_points: list[ProductivityBreakdownItem]


class ProductivityHistoryRow(BaseModel):
    target_date: date
    target_points: int
    realized_points: int
    target_percentage: float
    planned_task_count: int
    completed_task_count: int
    pending_task_count: int


class ProductivityPeriodReport(BaseModel):
    label: str
    start_date: date
    end_date: date
    target_points: int
    realized_points: int
    target_percentage: float
    average_daily_points: float
    average_daily_target_percentage: float
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    best_day: Optional[ProductivityHistoryRow] = None
    worst_day: Optional[ProductivityHistoryRow] = None
    daily_rows: list[ProductivityHistoryRow]
    classification_stats: list[ProductivityBreakdownItem]
    mental_effort_stats: list[ProductivityBreakdownItem]
    time_stats: list[ProductivityBreakdownItem]
    impact_stats: list[ProductivityBreakdownItem]


class ProductivityDashboard(BaseModel):
    today: ProductivityDaySummary
    recent_days: list[ProductivityHistoryRow]
    recent_classification_stats: list[ProductivityBreakdownItem]
    recent_mental_effort_stats: list[ProductivityBreakdownItem]
    recent_time_stats: list[ProductivityBreakdownItem]
    recent_impact_stats: list[ProductivityBreakdownItem]


class ProductivityHistoryResponse(BaseModel):
    rows: list[ProductivityHistoryRow]


class ProductivityTaskListResponse(BaseModel):
    date: date
    tasks: list[ProductivityTaskRead]


class ProductivityStatsResponse(BaseModel):
    start_date: date
    end_date: date
    items: list[ProductivityBreakdownItem]


class TaskPointsPreview(BaseModel):
    mental_effort: TaskScore
    time_requirement: TaskScore
    impact: TaskScore
    points: int

    @field_validator("points")
    @classmethod
    def _points_match_dimensions(cls, v: int, info):
        mental_effort = info.data.get("mental_effort")
        time_requirement = info.data.get("time_requirement")
        impact = info.data.get("impact")
        if mental_effort and time_requirement and impact:
            expected = total_task_points(mental_effort, time_requirement, impact)
            if expected != v:
                raise ValueError("Pontuação não corresponde aos fatores da tarefa")
        return v


def points_preview(
    mental_effort: TaskScore,
    time_requirement: TaskScore,
    impact: TaskScore,
) -> TaskPointsPreview:
    return TaskPointsPreview(
        mental_effort=mental_effort,
        time_requirement=time_requirement,
        impact=impact,
        points=total_task_points(mental_effort, time_requirement, impact),
    )


__all__ = [
    "DailyTargetRead",
    "DailyTargetUpsert",
    "ProductivityBreakdownItem",
    "ProductivityDashboard",
    "ProductivityDaySummary",
    "ProductivityHistoryResponse",
    "ProductivityHistoryRow",
    "ProductivityPeriodReport",
    "ProductivityStatsResponse",
    "ProductivityTaskCreate",
    "ProductivityTaskListResponse",
    "ProductivityTaskRead",
    "ProductivityTaskUpdate",
    "TaskPointsPreview",
    "TaskStatusChangeResponse",
    "TaskClassification",
    "TaskScore",
    "TaskStatus",
    "TaskWeekday",
    "_safe_percentage",
    "points_preview",
]
