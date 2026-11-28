from __future__ import annotations

from datetime import date

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import services as svc
from app.core.database import Base
from app.models.productivity import TaskClassification, TaskScore, TaskWeekday
from app.models.weekly_report import WeeklyReportMood, WeeklyReportStatus
from app.schemas.financial import (
    ExpenseCategoryCreate,
    FixedExpenseInstancePaymentUpdate,
    MonthPeriodCreate,
    RecurringExpenseCreate,
    VariableExpenseCreate,
)
from app.schemas.productivity import DailyTargetUpsert, ProductivityTaskCreate
from app.schemas.weekly_report import WeeklyReportFinalizeRequest, WeeklyReportSubjectiveUpdate


@pytest.fixture(scope="function")
def db() -> Session:
    engine = create_engine("sqlite:///:memory:", echo=False, future=True)
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    session: Session = testing_session()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


def _task(
    db: Session,
    *,
    title: str,
    weekday: TaskWeekday,
    start_date: date,
    mental_effort: TaskScore = TaskScore.MEDIO,
    time_requirement: TaskScore = TaskScore.MEDIO,
    impact: TaskScore = TaskScore.MEDIO,
):
    return svc.create_task(
        db,
        ProductivityTaskCreate(
            title=title,
            classification=TaskClassification.IMPORTANTE,
            weekday=weekday,
            start_date=start_date,
            mental_effort=mental_effort,
            time_requirement=time_requirement,
            impact=impact,
        ),
    )


def test_week_bounds_and_cross_month_year():
    assert svc.start_of_week(date(2026, 8, 30)) == date(2026, 8, 24)
    assert svc.end_of_week(date(2026, 8, 30)) == date(2026, 8, 30)
    assert svc.start_of_week(date(2027, 1, 1)) == date(2026, 12, 28)
    assert svc.end_of_week(date(2027, 1, 1)) == date(2027, 1, 3)


def test_auto_creation_is_idempotent(db: Session):
    first = svc.ensure_weekly_reports_up_to_date(db, reference_date=date(2026, 8, 30))
    second = svc.ensure_weekly_reports_up_to_date(db, reference_date=date(2026, 8, 30))

    assert first.created_count == 1
    assert second.created_count == 0
    reports = svc.list_weekly_reports(db, reference_date=date(2026, 8, 30))
    assert len(reports) == 1
    assert reports[0].week_start_date == date(2026, 8, 24)
    assert reports[0].week_end_date == date(2026, 8, 30)
    assert reports[0].status == WeeklyReportStatus.PENDENTE_FINALIZACAO


def test_auto_creation_on_monday_creates_previous_week_if_app_was_closed(db: Session):
    ensure = svc.ensure_weekly_reports_up_to_date(db, reference_date=date(2026, 8, 31))

    assert ensure.created_count == 1
    report = svc.list_weekly_reports(db, reference_date=date(2026, 8, 31))[0]
    assert report.week_start_date == date(2026, 8, 24)
    assert report.week_end_date == date(2026, 8, 30)


def test_weekly_detail_aggregates_productivity_totals(db: Session):
    monday = date(2026, 8, 24)
    wednesday = date(2026, 8, 26)
    svc.upsert_daily_target(db, monday, DailyTargetUpsert(target_points=10))
    svc.upsert_daily_target(db, wednesday, DailyTargetUpsert(target_points=8))

    monday_task = _task(
        db,
        title="Planejamento profundo",
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.ALTO,
    )
    wednesday_task = _task(
        db,
        title="Executar rotina",
        weekday=TaskWeekday.QUARTA,
        start_date=monday,
        mental_effort=TaskScore.BAIXO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.BAIXO,
    )
    svc.complete_task(db, monday_task.id, monday)
    svc.complete_task(db, wednesday_task.id, wednesday)

    report = svc.list_weekly_reports(db, reference_date=date(2026, 8, 30))[0]
    detail = svc.get_weekly_report_detail(db, report.id, reference_date=date(2026, 8, 30))

    assert detail.productivity.realized_points == 12
    assert detail.productivity.target_points == 18
    assert detail.productivity.target_percentage == 66.67
    assert len(detail.productivity.daily_rows) == 7


def test_financial_section_only_uses_variable_expenses_inside_week_even_across_months(db: Session):
    week_monday = date(2026, 8, 31)
    august = svc.create_period(db, MonthPeriodCreate(year=2026, month=8))
    september = svc.create_period(db, MonthPeriodCreate(year=2026, month=9))
    category = svc.create_category(db, ExpenseCategoryCreate(name="Alimentação", color="#22c55e"))

    svc.create_variable_expense(
        db,
        VariableExpenseCreate(
            period_id=august.id,
            description="Mercado agosto",
            amount="50.00",
            expense_date=date(2026, 8, 31),
            category_id=category.id,
        ),
    )
    svc.create_variable_expense(
        db,
        VariableExpenseCreate(
            period_id=september.id,
            description="Mercado setembro",
            amount="30.00",
            expense_date=date(2026, 9, 1),
            category_id=category.id,
        ),
    )
    svc.create_variable_expense(
        db,
        VariableExpenseCreate(
            period_id=september.id,
            description="Fora da semana",
            amount="999.00",
            expense_date=date(2026, 9, 7),
            category_id=category.id,
        ),
    )

    recurring = svc.create_recurring_expense(
        db,
        RecurringExpenseCreate(
            description="Academia",
            default_amount="80.00",
            started_at=date(2026, 8, 1),
        ),
    )
    september_fixed = [
        item
        for item in svc.list_fixed_expense_instances(db, september.id)
        if item.recurring_expense_id == recurring.id
    ][0]
    svc.set_fixed_instance_payment_status(
        db,
        september_fixed.id,
        FixedExpenseInstancePaymentUpdate(payment_status="PAGO"),
    )
    fixed_model = svc.get_fixed_instance(db, september_fixed.id)
    fixed_model.paid_at = date(2026, 9, 6)
    db.commit()

    report = svc.list_weekly_reports(db, reference_date=date(2026, 9, 6))[0]
    detail = svc.get_weekly_report_detail(db, report.id, reference_date=date(2026, 9, 6))

    assert detail.week_start_date == week_monday
    assert detail.week_end_date == date(2026, 9, 6)
    assert detail.financial.total_spent == "80.00"
    assert detail.financial.expense_count == 2
    assert [item.description for item in detail.financial.expenses] == [
        "Mercado agosto",
        "Mercado setembro",
    ]
    assert detail.financial.category_breakdown[0].category_name == "Alimentação"
    assert detail.financial.category_breakdown[0].amount == "80.00"


def test_diet_section_matches_exact_task_title_and_completion(db: Session):
    monday = date(2026, 8, 24)
    weekdays = [
        TaskWeekday.SEGUNDA,
        TaskWeekday.TERCA,
        TaskWeekday.QUARTA,
        TaskWeekday.QUINTA,
        TaskWeekday.SEXTA,
        TaskWeekday.SABADO,
        TaskWeekday.DOMINGO,
    ]
    dates = [monday, date(2026, 8, 25), date(2026, 8, 26), date(2026, 8, 27), date(2026, 8, 28), date(2026, 8, 29), date(2026, 8, 30)]

    created = []
    for weekday, target_date in zip(weekdays, dates, strict=True):
        created.append(_task(db, title="Fazer a dieta", weekday=weekday, start_date=monday))
    wrong_title = _task(db, title="Fazer dieta", weekday=TaskWeekday.TERCA, start_date=monday)

    for idx in [0, 2, 3, 5, 6]:
        svc.complete_task(db, created[idx].id, dates[idx])
    svc.complete_task(db, wrong_title.id, date(2026, 8, 25))

    report = svc.list_weekly_reports(db, reference_date=date(2026, 8, 30))[0]
    detail = svc.get_weekly_report_detail(db, report.id, reference_date=date(2026, 8, 30))

    assert detail.diet.completed_days == 5
    assert detail.diet.missed_days == 2
    assert detail.diet.completion_percentage == 71.43
    assert detail.diet.days[1].completed is False


def test_finalize_requires_fields_and_preserves_snapshot_history(db: Session):
    monday = date(2026, 8, 24)
    task = _task(
        db,
        title="Fechamento",
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.ALTO,
    )
    svc.complete_task(db, task.id, monday)
    report = svc.list_weekly_reports(db, reference_date=date(2026, 8, 30))[0]

    with pytest.raises(HTTPException):
        svc.finalize_weekly_report(db, report.id, WeeklyReportFinalizeRequest())

    svc.update_weekly_report_subjective(
        db,
        report.id,
        WeeklyReportSubjectiveUpdate(
            mood=WeeklyReportMood.GOOD,
            general_summary="Semana consistente e produtiva.",
        ),
    )
    finalized = svc.finalize_weekly_report(db, report.id, WeeklyReportFinalizeRequest())

    assert finalized.status == WeeklyReportStatus.FINALIZADO
    assert finalized.finalized_at is not None
    assert finalized.uses_snapshot is True
    assert finalized.productivity.realized_points == 8

    extra_task = _task(
        db,
        title="Mudança tardia",
        weekday=TaskWeekday.QUARTA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.ALTO,
        impact=TaskScore.ALTO,
    )
    svc.complete_task(db, extra_task.id, date(2026, 8, 26))

    reopened = svc.get_weekly_report_detail(db, report.id, reference_date=date(2026, 8, 30))
    assert reopened.productivity.realized_points == 8

    with pytest.raises(HTTPException):
        svc.update_weekly_report_subjective(
            db,
            report.id,
            WeeklyReportSubjectiveUpdate(general_summary="Tentativa de editar histórico"),
        )
