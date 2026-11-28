from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import services as svc
from app.core.database import Base
from app.models.productivity import (
    TASK_SCORE_POINTS,
    TaskClassification,
    TaskScore,
    TaskStatus,
    TaskWeekday,
    total_task_points,
)
from app.schemas.productivity import DailyTargetUpsert, ProductivityTaskCreate, ProductivityTaskUpdate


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
    classification: TaskClassification,
    weekday: TaskWeekday,
    start_date: date,
    mental_effort: TaskScore,
    time_requirement: TaskScore,
    impact: TaskScore,
):
    return svc.create_task(
        db,
        ProductivityTaskCreate(
            title=title,
            classification=classification,
            weekday=weekday,
            start_date=start_date,
            mental_effort=mental_effort,
            time_requirement=time_requirement,
            impact=impact,
        ),
    )


def test_score_mapping_and_total_points():
    assert TASK_SCORE_POINTS[TaskScore.BAIXO] == 1
    assert TASK_SCORE_POINTS[TaskScore.MEDIO] == 2
    assert TASK_SCORE_POINTS[TaskScore.ALTO] == 3
    assert total_task_points(TaskScore.BAIXO, TaskScore.MEDIO, TaskScore.ALTO) == 6


def test_weekly_task_appears_only_on_matching_weekday(db: Session):
    monday = date(2026, 8, 31)
    tuesday = date(2026, 9, 1)
    _task(
        db,
        title="Revisão semanal",
        classification=TaskClassification.IMPORTANTE,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.ALTO,
    )

    monday_tasks = svc.list_tasks_by_date(db, monday)
    tuesday_tasks = svc.list_tasks_by_date(db, tuesday)

    assert len(monday_tasks.tasks) == 1
    assert monday_tasks.tasks[0].title == "Revisão semanal"
    assert monday_tasks.tasks[0].occurrence_date == monday
    assert len(tuesday_tasks.tasks) == 0


def test_pending_occurrence_does_not_count_in_day_summary(db: Session):
    monday = date(2026, 8, 31)
    _task(
        db,
        title="Tarefa pendente",
        classification=TaskClassification.IMPORTANTE,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.BAIXO,
    )

    summary = svc.build_day_summary(db, monday)

    assert summary.realized_points == 0
    assert summary.planned_task_count == 1
    assert summary.completed_task_count == 0
    assert summary.pending_task_count == 1


def test_completed_occurrence_counts_in_day_summary(db: Session):
    monday = date(2026, 8, 31)
    task = _task(
        db,
        title="Tarefa concluída",
        classification=TaskClassification.IMPORTANTE,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.ALTO,
    )

    svc.complete_task(db, task.id, monday)
    summary = svc.build_day_summary(db, monday)

    assert summary.realized_points == 8
    assert summary.completed_task_count == 1
    assert summary.pending_task_count == 0


def test_reopened_occurrence_stops_counting(db: Session):
    monday = date(2026, 8, 31)
    task = _task(
        db,
        title="Tarefa reaberta",
        classification=TaskClassification.REDUCAO,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.BAIXO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.BAIXO,
    )

    svc.complete_task(db, task.id, monday)
    svc.reopen_task(db, task.id, monday)
    summary = svc.build_day_summary(db, monday)

    assert summary.realized_points == 0
    assert summary.completed_task_count == 0
    assert summary.pending_task_count == 1


@pytest.mark.parametrize(
    ("target_points", "score_sets", "expected_realized", "expected_percentage"),
    [
        (10, [(TaskScore.BAIXO, TaskScore.MEDIO, TaskScore.ALTO)], 6, 60.0),
        (10, [(TaskScore.ALTO, TaskScore.ALTO, TaskScore.ALTO), (TaskScore.BAIXO, TaskScore.BAIXO, TaskScore.BAIXO)], 12, 120.0),
        (18, [(TaskScore.ALTO, TaskScore.ALTO, TaskScore.ALTO), (TaskScore.MEDIO, TaskScore.MEDIO, TaskScore.ALTO)], 16, 88.89),
    ],
)
def test_target_percentage_under_equal_over(
    db: Session,
    target_points: int,
    score_sets: list[tuple[TaskScore, TaskScore, TaskScore]],
    expected_realized: int,
    expected_percentage: float,
):
    monday = date(2026, 8, 31)
    svc.upsert_daily_target(db, monday, DailyTargetUpsert(target_points=target_points))
    created = []
    for idx, (mental_effort, time_requirement, impact) in enumerate(score_sets, start=1):
        created.append(
            _task(
                db,
                title=f"Tarefa {idx}",
                classification=TaskClassification.IMPORTANTE,
                weekday=TaskWeekday.SEGUNDA,
                start_date=monday,
                mental_effort=mental_effort,
                time_requirement=time_requirement,
                impact=impact,
            )
        )
    for task in created:
        svc.complete_task(db, task.id, monday)

    summary = svc.build_day_summary(db, monday)

    assert summary.target_points == target_points
    assert summary.realized_points == expected_realized
    assert summary.target_percentage == expected_percentage


def test_weekly_report_calculates_totals_and_best_worst_day(db: Session):
    monday = date(2026, 8, 31)
    tuesday = date(2026, 9, 1)
    svc.upsert_daily_target(db, monday, DailyTargetUpsert(target_points=8))
    svc.upsert_daily_target(db, tuesday, DailyTargetUpsert(target_points=6))

    monday_task = _task(
        db,
        title="Planejamento",
        classification=TaskClassification.IMPORTANTE,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.MEDIO,
        impact=TaskScore.ALTO,
    )
    tuesday_task = _task(
        db,
        title="Revisão",
        classification=TaskClassification.REDUCAO,
        weekday=TaskWeekday.TERCA,
        start_date=monday,
        mental_effort=TaskScore.BAIXO,
        time_requirement=TaskScore.BAIXO,
        impact=TaskScore.MEDIO,
    )
    svc.complete_task(db, monday_task.id, monday)

    report = svc.build_weekly_report(db, monday)

    assert report.target_points == 14
    assert report.realized_points == 8
    assert report.total_tasks == 2
    assert report.completed_tasks == 1
    assert report.pending_tasks == 1
    assert report.best_day is not None
    assert report.best_day.target_date == monday
    assert report.worst_day is not None

    classification = {item.label: item for item in report.classification_stats}
    assert classification["Importante"].realized_points == 8
    assert classification["Redução"].task_count == 1


def test_monthly_report_and_dimension_breakdowns(db: Session):
    monday = date(2026, 8, 31)
    wednesday = date(2026, 9, 2)

    svc.upsert_daily_target(db, monday, DailyTargetUpsert(target_points=8))
    svc.upsert_daily_target(db, wednesday, DailyTargetUpsert(target_points=7))

    task1 = _task(
        db,
        title="Importante forte",
        classification=TaskClassification.IMPORTANTE,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.ALTO,
        time_requirement=TaskScore.ALTO,
        impact=TaskScore.ALTO,
    )
    task2 = _task(
        db,
        title="Reducao leve",
        classification=TaskClassification.REDUCAO,
        weekday=TaskWeekday.QUARTA,
        start_date=monday,
        mental_effort=TaskScore.BAIXO,
        time_requirement=TaskScore.BAIXO,
        impact=TaskScore.MEDIO,
    )
    svc.complete_task(db, task1.id, monday)

    report = svc.build_period_report(db, monday, wednesday, "Período teste")

    assert report.target_points == 15
    assert report.realized_points == 9
    assert report.completed_tasks == 1
    assert report.pending_tasks == 1

    mental = {item.label: item for item in report.mental_effort_stats}
    assert mental["Alto"].task_count == 1
    assert mental["Alto"].realized_points == 9
    assert mental["Baixo"].task_count == 1

    time_stats = {item.label: item for item in report.time_stats}
    assert time_stats["Alto"].task_count == 1
    assert time_stats["Baixo"].task_count == 1

    impact_stats = {item.label: item for item in report.impact_stats}
    assert impact_stats["Alto"].realized_points == 9
    assert impact_stats["Médio"].task_count == 1


def test_update_task_changes_future_occurrences_and_preserves_completed_past(db: Session):
    monday = date(2026, 8, 31)
    next_monday = date(2026, 9, 7)
    task = _task(
        db,
        title="Rotina semanal",
        classification=TaskClassification.IMPORTANTE,
        weekday=TaskWeekday.SEGUNDA,
        start_date=monday,
        mental_effort=TaskScore.BAIXO,
        time_requirement=TaskScore.BAIXO,
        impact=TaskScore.BAIXO,
    )

    svc.complete_task(db, task.id, monday)
    updated = svc.update_task(
        db,
        task.id,
        ProductivityTaskUpdate(
            title="Rotina semanal atualizada",
            mental_effort=TaskScore.ALTO,
            time_requirement=TaskScore.MEDIO,
            impact=TaskScore.ALTO,
        ),
    )

    next_day_tasks = svc.list_tasks_by_date(db, next_monday)
    assert updated.points == 8
    assert next_day_tasks.tasks[0].title == "Rotina semanal atualizada"
    assert next_day_tasks.tasks[0].points == 8

    old_day_tasks = svc.list_tasks_by_date(db, monday)
    assert old_day_tasks.tasks[0].title == "Rotina semanal"
    assert old_day_tasks.tasks[0].status == TaskStatus.CONCLUIDA
    assert old_day_tasks.tasks[0].points == 3
