from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.weekly_report import (
    WeeklyReportDetail,
    WeeklyReportEnsureResponse,
    WeeklyReportFinalizeRequest,
    WeeklyReportListItem,
    WeeklyReportSubjectiveUpdate,
)
from app.services import weekly_report_service as svc


router = APIRouter(prefix="/weekly-reports", tags=["weekly-reports"])


@router.post("/ensure", response_model=WeeklyReportEnsureResponse)
def ensure_reports(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return svc.ensure_weekly_reports_up_to_date(db, reference_date=reference_date)


@router.get("", response_model=list[WeeklyReportListItem])
def list_reports(
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return svc.list_weekly_reports(db, reference_date=reference_date)


@router.get("/{report_id}", response_model=WeeklyReportDetail)
def get_report(
    report_id: int,
    reference_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return svc.get_weekly_report_detail(db, report_id, reference_date=reference_date)


@router.patch("/{report_id}", response_model=WeeklyReportDetail)
def update_subjective_fields(
    report_id: int,
    data: WeeklyReportSubjectiveUpdate,
    db: Session = Depends(get_db),
):
    return svc.update_weekly_report_subjective(db, report_id, data)


@router.post("/{report_id}/finalize", response_model=WeeklyReportDetail)
def finalize_report(
    report_id: int,
    data: WeeklyReportFinalizeRequest,
    db: Session = Depends(get_db),
):
    return svc.finalize_weekly_report(db, report_id, data)
