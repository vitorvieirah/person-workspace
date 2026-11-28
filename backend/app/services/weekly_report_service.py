from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.financial import FixedExpenseInstance, PaymentStatus, VariableExpense
from app.models.productivity import (
    DailyProductivityTarget,
    ProductivityTask,
    ProductivityTaskOccurrence,
    TaskStatus,
)
from app.models.weekly_report import WeeklyReport, WeeklyReportStatus
from app.schemas.weekly_report import (
    WeeklyReportDetail,
    WeeklyReportDietDay,
    WeeklyReportDietSection,
    WeeklyReportEnsureResponse,
    WeeklyReportFinalizeRequest,
    WeeklyReportListItem,
    WeeklyReportProductivitySection,
    WeeklyReportSnapshot,
    WeeklyReportSubjectiveUpdate,
    financial_category_item,
    financial_expense_item,
)
from app.services.productivity_service import build_weekly_report, list_tasks_by_date


DIET_TASK_TITLE = "Fazer a dieta"
WEEKDAY_LABELS = [
    "Segunda",
    "Terça",
    "Quarta",
    "Quinta",
    "Sexta",
    "Sábado",
    "Domingo",
]


def _raise_404(message: str) -> None:
    raise HTTPException(status_code=404, detail=message)


def _raise_400(message: str) -> None:
    raise HTTPException(status_code=400, detail=message)


def _now_utc() -> datetime:
    return datetime.utcnow()


def start_of_week(reference_date: date) -> date:
    return reference_date - timedelta(days=reference_date.weekday())


def end_of_week(reference_date: date) -> date:
    return start_of_week(reference_date) + timedelta(days=6)


def latest_completed_week_end(reference_date: date) -> date:
    if reference_date.weekday() == 6:
        return reference_date
    return reference_date - timedelta(days=reference_date.weekday() + 1)


def _daterange(start_date: date, end_date: date) -> list[date]:
    days = (end_date - start_date).days
    return [start_date + timedelta(days=offset) for offset in range(days + 1)]


def _first_relevant_date(db: Session) -> date | None:
    candidates = [
        db.execute(select(func.min(WeeklyReport.week_start_date))).scalar_one(),
        db.execute(select(func.min(DailyProductivityTarget.target_date))).scalar_one(),
        db.execute(select(func.min(ProductivityTask.start_date))).scalar_one(),
        db.execute(select(func.min(ProductivityTaskOccurrence.occurrence_date))).scalar_one(),
        db.execute(select(func.min(VariableExpense.expense_date))).scalar_one(),
        db.execute(
            select(func.min(FixedExpenseInstance.paid_at)).where(
                FixedExpenseInstance.payment_status == PaymentStatus.PAGO,
                FixedExpenseInstance.paid_at.is_not(None),
            )
        ).scalar_one(),
    ]
    valid = [item for item in candidates if item is not None]
    return min(valid) if valid else None


def _create_weekly_report(db: Session, week_start_date: date) -> WeeklyReport:
    report = WeeklyReport(
        week_start_date=week_start_date,
        week_end_date=week_start_date + timedelta(days=6),
        status=WeeklyReportStatus.PENDENTE_FINALIZACAO,
    )
    db.add(report)
    db.flush()
    return report


def ensure_weekly_reports_up_to_date(
    db: Session,
    reference_date: date | None = None,
) -> WeeklyReportEnsureResponse:
    today = reference_date or date.today()
    last_completed_end = latest_completed_week_end(today)
    last_completed_start = last_completed_end - timedelta(days=6)

    first_relevant = _first_relevant_date(db)
    baseline_start = (
        min(start_of_week(first_relevant), last_completed_start)
        if first_relevant is not None
        else last_completed_start
    )

    existing_starts = {
        row[0]
        for row in db.execute(select(WeeklyReport.week_start_date)).all()
    }

    created: list[int] = []
    cursor = baseline_start
    while cursor <= last_completed_start:
        if cursor not in existing_starts:
            created_report = _create_weekly_report(db, cursor)
            created.append(created_report.id)
            existing_starts.add(cursor)
        cursor += timedelta(days=7)

    if created:
        db.commit()
    return WeeklyReportEnsureResponse(
        created_count=len(created),
        created_report_ids=created,
    )


def _get_report(db: Session, report_id: int) -> WeeklyReport:
    report = db.get(WeeklyReport, report_id)
    if report is None:
        _raise_404("Relatório semanal não encontrado")
    return report


def list_weekly_reports(
    db: Session,
    reference_date: date | None = None,
) -> list[WeeklyReportListItem]:
    ensure_weekly_reports_up_to_date(db, reference_date=reference_date)
    rows = db.execute(
        select(WeeklyReport).order_by(WeeklyReport.week_start_date.desc())
    ).scalars().all()
    return [WeeklyReportListItem.model_validate(row) for row in rows]


def _build_productivity_section_for_report(
    db: Session,
    report: WeeklyReport,
) -> WeeklyReportProductivitySection:
    weekly = build_weekly_report(db, report.week_start_date)
    return WeeklyReportProductivitySection(
        realized_points=weekly.realized_points,
        target_points=weekly.target_points,
        target_percentage=weekly.target_percentage,
        daily_rows=weekly.daily_rows,
    )


def _build_financial_section(db: Session, report: WeeklyReport):
    variable_rows = db.execute(
        select(VariableExpense)
        .options(selectinload(VariableExpense.category))
        .where(
            VariableExpense.expense_date >= report.week_start_date,
            VariableExpense.expense_date <= report.week_end_date,
        )
        .order_by(VariableExpense.expense_date.asc(), VariableExpense.id.asc())
    ).scalars().all()

    expenses = []
    category_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    total_spent = Decimal("0.00")

    for expense in variable_rows:
        amount = Decimal(str(expense.amount))
        total_spent += amount
        expenses.append(
            financial_expense_item(
                source_type="Variável",
                event_date=expense.expense_date,
                description=expense.description,
                amount=amount,
                category_name=expense.category.name if expense.category else None,
            )
        )
        if expense.category is not None:
            category_totals[expense.category.name] += amount

    category_breakdown = [
        financial_category_item(category_name=name, amount=amount)
        for name, amount in sorted(
            category_totals.items(),
            key=lambda item: item[1],
            reverse=True,
        )
    ]

    return {
        "total_spent": f"{total_spent:.2f}",
        "expense_count": len(expenses),
        "expenses": expenses,
        "category_breakdown": category_breakdown,
    }


def _build_diet_section(db: Session, report: WeeklyReport) -> WeeklyReportDietSection:
    days: list[WeeklyReportDietDay] = []
    completed_days = 0

    for target_date in _daterange(report.week_start_date, report.week_end_date):
        day_tasks = list_tasks_by_date(db, target_date).tasks
        completed = any(
            task.title == DIET_TASK_TITLE and task.status == TaskStatus.CONCLUIDA
            for task in day_tasks
        )
        if completed:
            completed_days += 1
        days.append(
            WeeklyReportDietDay(
                target_date=target_date,
                weekday_label=WEEKDAY_LABELS[target_date.weekday()],
                completed=completed,
            )
        )

    missed_days = len(days) - completed_days
    return WeeklyReportDietSection(
        days=days,
        completed_days=completed_days,
        missed_days=missed_days,
        completion_percentage=round((completed_days / len(days)) * 100, 2) if days else 0.0,
    )


def _build_snapshot(db: Session, report: WeeklyReport) -> WeeklyReportSnapshot:
    return WeeklyReportSnapshot(
        productivity=_build_productivity_section_for_report(db, report),
        financial=_build_financial_section(db, report),
        diet=_build_diet_section(db, report),
    )


def _detail_from_report(
    db: Session,
    report: WeeklyReport,
) -> WeeklyReportDetail:
    snapshot = None
    if report.status == WeeklyReportStatus.FINALIZADO and report.snapshot_data is not None:
        snapshot = WeeklyReportSnapshot.model_validate(report.snapshot_data)

    if snapshot is None:
        snapshot = _build_snapshot(db, report)
        uses_snapshot = False
    else:
        uses_snapshot = True

    return WeeklyReportDetail(
        id=report.id,
        week_start_date=report.week_start_date,
        week_end_date=report.week_end_date,
        status=report.status,
        mood=report.mood,
        general_summary=report.general_summary,
        created_at=report.created_at,
        updated_at=report.updated_at,
        finalized_at=report.finalized_at,
        is_read_only=report.status == WeeklyReportStatus.FINALIZADO,
        uses_snapshot=uses_snapshot,
        productivity=snapshot.productivity,
        financial=snapshot.financial,
        diet=snapshot.diet,
    )


def get_weekly_report_detail(
    db: Session,
    report_id: int,
    reference_date: date | None = None,
) -> WeeklyReportDetail:
    ensure_weekly_reports_up_to_date(db, reference_date=reference_date)
    report = _get_report(db, report_id)
    return _detail_from_report(db, report)


def update_weekly_report_subjective(
    db: Session,
    report_id: int,
    data: WeeklyReportSubjectiveUpdate,
) -> WeeklyReportDetail:
    report = _get_report(db, report_id)
    if report.status == WeeklyReportStatus.FINALIZADO:
        _raise_400("Relatório finalizado não pode mais ser editado")

    payload = data.model_dump(exclude_unset=True)
    if "general_summary" in payload and payload["general_summary"] is not None:
        payload["general_summary"] = payload["general_summary"].strip()

    for key, value in payload.items():
        setattr(report, key, value)

    db.commit()
    db.refresh(report)
    return _detail_from_report(db, report)


def finalize_weekly_report(
    db: Session,
    report_id: int,
    data: WeeklyReportFinalizeRequest,
) -> WeeklyReportDetail:
    report = _get_report(db, report_id)
    if report.status == WeeklyReportStatus.FINALIZADO:
        _raise_400("Relatório já está finalizado")

    payload = data.model_dump(exclude_unset=True)
    if "general_summary" in payload and payload["general_summary"] is not None:
        payload["general_summary"] = payload["general_summary"].strip()
    for key, value in payload.items():
        setattr(report, key, value)

    if report.mood is None:
        _raise_400("Selecione o sentimento da semana antes de finalizar")
    if report.general_summary is None or not report.general_summary.strip():
        _raise_400("Preencha o resumo geral antes de finalizar")

    snapshot = _build_snapshot(db, report)
    report.snapshot_data = snapshot.model_dump(mode="json")
    report.status = WeeklyReportStatus.FINALIZADO
    report.finalized_at = _now_utc()
    db.commit()
    db.refresh(report)
    return _detail_from_report(db, report)
