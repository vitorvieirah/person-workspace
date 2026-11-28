from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.productivity import (
    DailyTargetRead,
    DailyTargetUpsert,
    ProductivityDashboard,
    ProductivityDaySummary,
    ProductivityHistoryResponse,
    ProductivityPeriodReport,
    ProductivityStatsResponse,
    ProductivityTaskCreate,
    ProductivityTaskListResponse,
    ProductivityTaskRead,
    ProductivityTaskUpdate,
    TaskPointsPreview,
    TaskScore,
    TaskStatusChangeResponse,
    points_preview,
)
from app.services import productivity_service as svc


router = APIRouter(prefix="/productivity", tags=["productivity"])


@router.get("/dashboard/today", response_model=ProductivityDashboard)
def get_today_dashboard(db: Session = Depends(get_db)):
    return svc.build_dashboard(db, date.today())


@router.get("/days/{target_date}", response_model=ProductivityDaySummary)
def get_day_summary(target_date: date, db: Session = Depends(get_db)):
    return svc.build_day_summary(db, target_date)


@router.get("/history", response_model=ProductivityHistoryResponse)
def get_history(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    return svc.list_history(db, start_date=start_date, end_date=end_date, limit=limit)


@router.get("/reports/weekly", response_model=ProductivityPeriodReport)
def get_weekly_report(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return svc.build_weekly_report(db, reference_date or date.today())


@router.get("/reports/monthly", response_model=ProductivityPeriodReport)
def get_monthly_report(year: int, month: int, db: Session = Depends(get_db)):
    return svc.build_monthly_report(db, year, month)


@router.get("/reports/period", response_model=ProductivityPeriodReport)
def get_custom_period_report(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return svc.build_period_report(
        db,
        start_date=start_date,
        end_date=end_date,
        label=f"Período {start_date.isoformat()} até {end_date.isoformat()}",
    )


@router.get("/reports/stats/classification", response_model=ProductivityStatsResponse)
def get_classification_stats(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return svc.build_stats_by_classification(db, start_date, end_date)


@router.get("/reports/stats/mental-effort", response_model=ProductivityStatsResponse)
def get_mental_effort_stats(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return svc.build_stats_by_mental_effort(db, start_date, end_date)


@router.get("/reports/stats/time", response_model=ProductivityStatsResponse)
def get_time_stats(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return svc.build_stats_by_time_requirement(db, start_date, end_date)


@router.get("/reports/stats/impact", response_model=ProductivityStatsResponse)
def get_impact_stats(start_date: date, end_date: date, db: Session = Depends(get_db)):
    return svc.build_stats_by_impact(db, start_date, end_date)


@router.get("/targets/{target_date}", response_model=DailyTargetRead | None)
def get_daily_target(target_date: date, db: Session = Depends(get_db)):
    return svc.get_daily_target_read(db, target_date)


@router.put("/targets/{target_date}", response_model=DailyTargetRead)
def upsert_daily_target(target_date: date, data: DailyTargetUpsert, db: Session = Depends(get_db)):
    return svc.upsert_daily_target(db, target_date, data)


@router.get("/tasks", response_model=ProductivityTaskListResponse)
def list_tasks(target_date: date, db: Session = Depends(get_db)):
    return svc.list_tasks_by_date(db, target_date)


@router.get("/tasks/points-preview", response_model=TaskPointsPreview)
def get_points_preview(
    mental_effort: TaskScore,
    time_requirement: TaskScore,
    impact: TaskScore,
):
    return points_preview(
        mental_effort=mental_effort,
        time_requirement=time_requirement,
        impact=impact,
    )


@router.get("/tasks/{task_id}", response_model=ProductivityTaskRead)
def get_task(task_id: int, db: Session = Depends(get_db)):
    return svc.get_task_read(db, task_id)


@router.post("/tasks", response_model=ProductivityTaskRead, status_code=status.HTTP_201_CREATED)
def create_task(data: ProductivityTaskCreate, db: Session = Depends(get_db)):
    return svc.create_task(db, data)


@router.put("/tasks/{task_id}", response_model=ProductivityTaskRead)
def update_task(task_id: int, data: ProductivityTaskUpdate, db: Session = Depends(get_db)):
    return svc.update_task(db, task_id, data)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    svc.delete_task(db, task_id)
    return None


@router.patch("/tasks/{task_id}/complete", response_model=TaskStatusChangeResponse)
def complete_task(task_id: int, target_date: date, db: Session = Depends(get_db)):
    return svc.complete_task(db, task_id, target_date)


@router.patch("/tasks/{task_id}/reopen", response_model=TaskStatusChangeResponse)
def reopen_task(task_id: int, target_date: date, db: Session = Depends(get_db)):
    return svc.reopen_task(db, task_id, target_date)
