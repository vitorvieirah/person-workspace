from __future__ import annotations

from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import mean

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.productivity import (
    DailyProductivityTarget,
    ProductivityTask,
    ProductivityTaskOccurrence,
    TASK_WEEKDAY_TO_INDEX,
    TaskClassification,
    TaskScore,
    TaskStatus,
    TaskWeekday,
)
from app.schemas.productivity import (
    DailyTargetRead,
    DailyTargetUpsert,
    ProductivityBreakdownItem,
    ProductivityDashboard,
    ProductivityDaySummary,
    ProductivityHistoryResponse,
    ProductivityHistoryRow,
    ProductivityPeriodReport,
    ProductivityStatsResponse,
    ProductivityTaskCreate,
    ProductivityTaskListResponse,
    ProductivityTaskRead,
    ProductivityTaskUpdate,
    TaskStatusChangeResponse,
    _safe_percentage,
)


def _raise_404(message: str) -> None:
    raise HTTPException(status_code=404, detail=message)


def _raise_400(message: str) -> None:
    raise HTTPException(status_code=400, detail=message)


def _task_to_read(
    task: ProductivityTask,
    occurrence: ProductivityTaskOccurrence | None = None,
) -> ProductivityTaskRead:
    return ProductivityTaskRead.model_validate(
        {
            "id": task.id,
            "title": occurrence.title if occurrence else task.title,
            "classification": occurrence.classification if occurrence else task.classification,
            "weekday": task.weekday,
            "mental_effort": occurrence.mental_effort if occurrence else task.mental_effort,
            "time_requirement": occurrence.time_requirement if occurrence else task.time_requirement,
            "impact": occurrence.impact if occurrence else task.impact,
            "start_date": task.start_date,
            "is_active": task.is_active,
            "occurrence_date": occurrence.occurrence_date if occurrence else None,
            "status": occurrence.status if occurrence else None,
            "completed_at": occurrence.completed_at if occurrence else None,
            "points": occurrence.points if occurrence else task.points,
            "notes": occurrence.notes if occurrence else task.notes,
            "created_at": task.created_at,
            "updated_at": occurrence.updated_at if occurrence else task.updated_at,
        }
    )


def _history_row(
    row_date: date,
    target_points: int,
    realized_points: int,
    planned_task_count: int,
    completed_task_count: int,
    pending_task_count: int,
) -> ProductivityHistoryRow:
    return ProductivityHistoryRow(
        target_date=row_date,
        target_points=target_points,
        realized_points=realized_points,
        target_percentage=_safe_percentage(realized_points, target_points),
        planned_task_count=planned_task_count,
        completed_task_count=completed_task_count,
        pending_task_count=pending_task_count,
    )


def _daterange(start_date: date, end_date: date) -> list[date]:
    days = (end_date - start_date).days
    return [start_date + timedelta(days=offset) for offset in range(days + 1)]


def _task_dates_in_range(task: ProductivityTask, start_date: date, end_date: date) -> list[date]:
    effective_start = max(start_date, task.start_date)
    if effective_start > end_date:
        return []
    return [
        current_date
        for current_date in _daterange(effective_start, end_date)
        if current_date.weekday() == TASK_WEEKDAY_TO_INDEX[task.weekday]
    ]


def _build_occurrence(task: ProductivityTask, occurrence_date: date) -> ProductivityTaskOccurrence:
    return ProductivityTaskOccurrence(
        task_id=task.id,
        occurrence_date=occurrence_date,
        title=task.title,
        classification=task.classification,
        mental_effort=task.mental_effort,
        time_requirement=task.time_requirement,
        impact=task.impact,
        status=TaskStatus.PENDENTE,
        completed_at=None,
        notes=task.notes,
    )


def _ensure_occurrences_for_range(db: Session, start_date: date, end_date: date) -> None:
    active_tasks = db.execute(
        select(ProductivityTask)
        .where(ProductivityTask.is_active.is_(True), ProductivityTask.start_date <= end_date)
        .order_by(ProductivityTask.id.asc())
    ).scalars().all()
    if not active_tasks:
        return

    task_ids = [task.id for task in active_tasks]
    existing_rows = db.execute(
        select(ProductivityTaskOccurrence.task_id, ProductivityTaskOccurrence.occurrence_date).where(
            ProductivityTaskOccurrence.task_id.in_(task_ids),
            ProductivityTaskOccurrence.occurrence_date >= start_date,
            ProductivityTaskOccurrence.occurrence_date <= end_date,
        )
    ).all()
    existing = {(row.task_id, row.occurrence_date) for row in existing_rows}

    new_rows: list[ProductivityTaskOccurrence] = []
    for task in active_tasks:
        for occurrence_date in _task_dates_in_range(task, start_date, end_date):
            key = (task.id, occurrence_date)
            if key not in existing:
                new_rows.append(_build_occurrence(task, occurrence_date))
                existing.add(key)

    if new_rows:
        db.add_all(new_rows)
        db.commit()


def _get_occurrences_between(
    db: Session,
    start_date: date,
    end_date: date,
) -> list[ProductivityTaskOccurrence]:
    _ensure_occurrences_for_range(db, start_date, end_date)
    stmt = (
        select(ProductivityTaskOccurrence)
        .where(
            ProductivityTaskOccurrence.occurrence_date >= start_date,
            ProductivityTaskOccurrence.occurrence_date <= end_date,
        )
        .order_by(
            ProductivityTaskOccurrence.occurrence_date.asc(),
            ProductivityTaskOccurrence.status.asc(),
            ProductivityTaskOccurrence.id.asc(),
        )
    )
    return db.execute(stmt).scalars().all()


def _get_targets_between(
    db: Session, start_date: date, end_date: date
) -> dict[date, DailyProductivityTarget]:
    stmt = (
        select(DailyProductivityTarget)
        .where(
            DailyProductivityTarget.target_date >= start_date,
            DailyProductivityTarget.target_date <= end_date,
        )
        .order_by(DailyProductivityTarget.target_date.asc())
    )
    rows = db.execute(stmt).scalars().all()
    return {row.target_date: row for row in rows}


def _group_occurrences_by_date(
    occurrences: list[ProductivityTaskOccurrence],
) -> dict[date, list[ProductivityTaskOccurrence]]:
    grouped: dict[date, list[ProductivityTaskOccurrence]] = defaultdict(list)
    for occurrence in occurrences:
        grouped[occurrence.occurrence_date].append(occurrence)
    return grouped


def _build_breakdown(
    occurrences: list[ProductivityTaskOccurrence],
    by: str,
) -> list[ProductivityBreakdownItem]:
    if by == "classification":
        ordered = [
            TaskClassification.REDUCAO,
            TaskClassification.INSUPLEMENTAL,
            TaskClassification.IMPORTANTE,
        ]
        key_fn = lambda occurrence: occurrence.classification
    elif by == "mental_effort":
        ordered = [TaskScore.BAIXO, TaskScore.MEDIO, TaskScore.ALTO]
        key_fn = lambda occurrence: occurrence.mental_effort
    elif by == "time_requirement":
        ordered = [TaskScore.BAIXO, TaskScore.MEDIO, TaskScore.ALTO]
        key_fn = lambda occurrence: occurrence.time_requirement
    elif by == "impact":
        ordered = [TaskScore.BAIXO, TaskScore.MEDIO, TaskScore.ALTO]
        key_fn = lambda occurrence: occurrence.impact
    else:
        raise ValueError("Invalid breakdown type")

    realized_total = sum(
        occurrence.points
        for occurrence in occurrences
        if occurrence.status == TaskStatus.CONCLUIDA
    )
    items: list[ProductivityBreakdownItem] = []
    for item in ordered:
        bucket = [occurrence for occurrence in occurrences if key_fn(occurrence) == item]
        completed = [occurrence for occurrence in bucket if occurrence.status == TaskStatus.CONCLUIDA]
        pending = [occurrence for occurrence in bucket if occurrence.status == TaskStatus.PENDENTE]
        total_points = sum(occurrence.points for occurrence in bucket)
        realized_points = sum(occurrence.points for occurrence in completed)
        items.append(
            ProductivityBreakdownItem(
                key=item.name,
                label=item.value,
                task_count=len(bucket),
                completed_task_count=len(completed),
                pending_task_count=len(pending),
                total_points=total_points,
                realized_points=realized_points,
                percentage_of_realized_points=(
                    round((realized_points / realized_total) * 100, 2) if realized_total else 0.0
                ),
            )
        )
    return items


def _build_day_summary_from_occurrences(
    target_date: date,
    occurrences: list[ProductivityTaskOccurrence],
    target_points: int,
) -> ProductivityDaySummary:
    completed = [occurrence for occurrence in occurrences if occurrence.status == TaskStatus.CONCLUIDA]
    pending = [occurrence for occurrence in occurrences if occurrence.status == TaskStatus.PENDENTE]
    realized_points = sum(occurrence.points for occurrence in completed)
    return ProductivityDaySummary(
        target_date=target_date,
        target_points=target_points,
        realized_points=realized_points,
        target_percentage=_safe_percentage(realized_points, target_points),
        planned_task_count=len(occurrences),
        completed_task_count=len(completed),
        pending_task_count=len(pending),
        classification_points=_build_breakdown(occurrences, by="classification"),
        mental_effort_points=_build_breakdown(occurrences, by="mental_effort"),
        time_points=_build_breakdown(occurrences, by="time_requirement"),
        impact_points=_build_breakdown(occurrences, by="impact"),
    )


def get_target_by_date(db: Session, target_date: date) -> DailyProductivityTarget | None:
    stmt = select(DailyProductivityTarget).where(DailyProductivityTarget.target_date == target_date)
    return db.execute(stmt).scalar_one_or_none()


def upsert_daily_target(
    db: Session, target_date: date, data: DailyTargetUpsert
) -> DailyProductivityTarget:
    target = get_target_by_date(db, target_date)
    if target is None:
        target = DailyProductivityTarget(
            target_date=target_date,
            target_points=data.target_points,
            notes=data.notes,
        )
        db.add(target)
    else:
        target.target_points = data.target_points
        target.notes = data.notes
    db.commit()
    db.refresh(target)
    return target


def get_daily_target_read(db: Session, target_date: date) -> DailyTargetRead | None:
    target = get_target_by_date(db, target_date)
    return DailyTargetRead.model_validate(target) if target is not None else None


def _get_task_occurrence(
    db: Session,
    task_id: int,
    target_date: date,
) -> ProductivityTaskOccurrence | None:
    stmt = select(ProductivityTaskOccurrence).where(
        ProductivityTaskOccurrence.task_id == task_id,
        ProductivityTaskOccurrence.occurrence_date == target_date,
    )
    return db.execute(stmt).scalar_one_or_none()


def list_tasks_by_date(db: Session, target_date: date) -> ProductivityTaskListResponse:
    occurrences = _get_occurrences_between(db, target_date, target_date)
    task_ids = [occurrence.task_id for occurrence in occurrences]
    tasks_by_id: dict[int, ProductivityTask] = {}
    if task_ids:
        task_rows = db.execute(
            select(ProductivityTask).where(ProductivityTask.id.in_(task_ids))
        ).scalars().all()
        tasks_by_id = {task.id: task for task in task_rows}
    return ProductivityTaskListResponse(
        date=target_date,
        tasks=[
            _task_to_read(tasks_by_id[occurrence.task_id], occurrence)
            for occurrence in occurrences
            if occurrence.task_id in tasks_by_id
        ],
    )


def _list_occurrence_models_by_date(
    db: Session,
    target_date: date,
) -> list[ProductivityTaskOccurrence]:
    return _get_occurrences_between(db, target_date, target_date)


def get_task(db: Session, task_id: int) -> ProductivityTask:
    task = db.get(ProductivityTask, task_id)
    if task is None:
        _raise_404("Tarefa não encontrada")
    return task


def get_task_read(db: Session, task_id: int) -> ProductivityTaskRead:
    return _task_to_read(get_task(db, task_id))


def create_task(db: Session, data: ProductivityTaskCreate) -> ProductivityTaskRead:
    task = ProductivityTask(
        title=data.title.strip(),
        classification=data.classification,
        weekday=data.weekday,
        mental_effort=data.mental_effort,
        time_requirement=data.time_requirement,
        impact=data.impact,
        start_date=data.start_date,
        is_active=True,
        notes=data.notes,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_to_read(task)


def _delete_future_pending_occurrences(
    db: Session,
    task_id: int,
    from_date: date,
) -> None:
    rows = db.execute(
        select(ProductivityTaskOccurrence).where(
            ProductivityTaskOccurrence.task_id == task_id,
            ProductivityTaskOccurrence.occurrence_date >= from_date,
            ProductivityTaskOccurrence.status == TaskStatus.PENDENTE,
        )
    ).scalars().all()
    for row in rows:
        db.delete(row)


def update_task(db: Session, task_id: int, data: ProductivityTaskUpdate) -> ProductivityTaskRead:
    task = get_task(db, task_id)
    payload = data.model_dump(exclude_unset=True)
    if "title" in payload and payload["title"] is not None:
        payload["title"] = payload["title"].strip()
    for key, value in payload.items():
        setattr(task, key, value)

    _delete_future_pending_occurrences(db, task.id, date.today())
    db.commit()
    db.refresh(task)
    return _task_to_read(task)


def delete_task(db: Session, task_id: int) -> None:
    task = get_task(db, task_id)
    task.is_active = False
    _delete_future_pending_occurrences(db, task.id, date.today())
    db.commit()


def _validate_occurrence_date_for_task(task: ProductivityTask, target_date: date) -> None:
    if target_date < task.start_date:
        _raise_400("A tarefa ainda não estava ativa nessa data")
    if target_date.weekday() != TASK_WEEKDAY_TO_INDEX[task.weekday]:
        _raise_400("A tarefa não está agendada para esse dia da semana")


def _get_or_create_occurrence_for_task_date(
    db: Session,
    task: ProductivityTask,
    target_date: date,
) -> ProductivityTaskOccurrence:
    _validate_occurrence_date_for_task(task, target_date)
    occurrence = _get_task_occurrence(db, task.id, target_date)
    if occurrence is not None:
        return occurrence
    if not task.is_active:
        _raise_404("Tarefa inativa")
    occurrence = _build_occurrence(task, target_date)
    db.add(occurrence)
    db.commit()
    db.refresh(occurrence)
    return occurrence


def complete_task(db: Session, task_id: int, target_date: date) -> TaskStatusChangeResponse:
    task = get_task(db, task_id)
    occurrence = _get_or_create_occurrence_for_task_date(db, task, target_date)
    occurrence.status = TaskStatus.CONCLUIDA
    occurrence.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(occurrence)
    return TaskStatusChangeResponse.model_validate(_task_to_read(task, occurrence).model_dump())


def reopen_task(db: Session, task_id: int, target_date: date) -> TaskStatusChangeResponse:
    task = get_task(db, task_id)
    occurrence = _get_or_create_occurrence_for_task_date(db, task, target_date)
    occurrence.status = TaskStatus.PENDENTE
    occurrence.completed_at = None
    db.commit()
    db.refresh(occurrence)
    return TaskStatusChangeResponse.model_validate(_task_to_read(task, occurrence).model_dump())


def build_day_summary(db: Session, target_date: date) -> ProductivityDaySummary:
    occurrence_rows = _list_occurrence_models_by_date(db, target_date)
    target = get_target_by_date(db, target_date)
    target_points = target.target_points if target else 0
    return _build_day_summary_from_occurrences(target_date, occurrence_rows, target_points)


def list_history(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 30,
) -> ProductivityHistoryResponse:
    if end_date is None:
        end_date = date.today()
    if start_date is None:
        start_date = end_date - timedelta(days=max(limit - 1, 0))
    occurrences = _get_occurrences_between(db, start_date, end_date)
    occurrences_by_date = _group_occurrences_by_date(occurrences)
    targets_by_date = _get_targets_between(db, start_date, end_date)
    rows = []
    for row_date in reversed(_daterange(start_date, end_date)):
        day_occurrences = occurrences_by_date.get(row_date, [])
        completed = [
            occurrence
            for occurrence in day_occurrences
            if occurrence.status == TaskStatus.CONCLUIDA
        ]
        rows.append(
            _history_row(
                row_date=row_date,
                target_points=(
                    targets_by_date.get(row_date).target_points if row_date in targets_by_date else 0
                ),
                realized_points=sum(occurrence.points for occurrence in completed),
                planned_task_count=len(day_occurrences),
                completed_task_count=len(completed),
                pending_task_count=len(day_occurrences) - len(completed),
            )
        )
    return ProductivityHistoryResponse(rows=rows)


def get_week_bounds(reference_date: date) -> tuple[date, date]:
    start_date = reference_date - timedelta(days=reference_date.weekday())
    end_date = start_date + timedelta(days=6)
    return start_date, end_date


def get_month_bounds(year: int, month: int) -> tuple[date, date]:
    start_date = date(year, month, 1)
    end_date = date(year, month, monthrange(year, month)[1])
    return start_date, end_date


def build_period_report(
    db: Session, start_date: date, end_date: date, label: str
) -> ProductivityPeriodReport:
    occurrences = _get_occurrences_between(db, start_date, end_date)
    occurrences_by_date = _group_occurrences_by_date(occurrences)
    targets_by_date = _get_targets_between(db, start_date, end_date)

    daily_rows: list[ProductivityHistoryRow] = []
    for row_date in _daterange(start_date, end_date):
        day_occurrences = occurrences_by_date.get(row_date, [])
        completed = [
            occurrence
            for occurrence in day_occurrences
            if occurrence.status == TaskStatus.CONCLUIDA
        ]
        daily_rows.append(
            _history_row(
                row_date=row_date,
                target_points=(
                    targets_by_date.get(row_date).target_points if row_date in targets_by_date else 0
                ),
                realized_points=sum(occurrence.points for occurrence in completed),
                planned_task_count=len(day_occurrences),
                completed_task_count=len(completed),
                pending_task_count=len(day_occurrences) - len(completed),
            )
        )

    completed_occurrences = [
        occurrence for occurrence in occurrences if occurrence.status == TaskStatus.CONCLUIDA
    ]
    pending_occurrences = [
        occurrence for occurrence in occurrences if occurrence.status == TaskStatus.PENDENTE
    ]
    target_points = sum(row.target_points for row in daily_rows)
    realized_points = sum(row.realized_points for row in daily_rows)

    best_day = (
        max(daily_rows, key=lambda row: (row.realized_points, row.target_percentage))
        if daily_rows
        else None
    )
    worst_day = (
        min(daily_rows, key=lambda row: (row.realized_points, row.target_percentage))
        if daily_rows
        else None
    )

    avg_daily_points = round(realized_points / len(daily_rows), 2) if daily_rows else 0.0
    avg_daily_target_percentage = (
        round(mean(row.target_percentage for row in daily_rows), 2) if daily_rows else 0.0
    )

    return ProductivityPeriodReport(
        label=label,
        start_date=start_date,
        end_date=end_date,
        target_points=target_points,
        realized_points=realized_points,
        target_percentage=_safe_percentage(realized_points, target_points),
        average_daily_points=avg_daily_points,
        average_daily_target_percentage=avg_daily_target_percentage,
        total_tasks=len(occurrences),
        completed_tasks=len(completed_occurrences),
        pending_tasks=len(pending_occurrences),
        best_day=best_day,
        worst_day=worst_day,
        daily_rows=daily_rows,
        classification_stats=_build_breakdown(occurrences, by="classification"),
        mental_effort_stats=_build_breakdown(occurrences, by="mental_effort"),
        time_stats=_build_breakdown(occurrences, by="time_requirement"),
        impact_stats=_build_breakdown(occurrences, by="impact"),
    )


def build_weekly_report(db: Session, reference_date: date) -> ProductivityPeriodReport:
    start_date, end_date = get_week_bounds(reference_date)
    label = f"Semana de {start_date.isoformat()} até {end_date.isoformat()}"
    return build_period_report(db, start_date, end_date, label=label)


def build_monthly_report(db: Session, year: int, month: int) -> ProductivityPeriodReport:
    start_date, end_date = get_month_bounds(year, month)
    label = f"Mês {month:02d}/{year}"
    return build_period_report(db, start_date, end_date, label=label)


def build_stats_by_classification(
    db: Session, start_date: date, end_date: date
) -> ProductivityStatsResponse:
    occurrences = _get_occurrences_between(db, start_date, end_date)
    return ProductivityStatsResponse(
        start_date=start_date,
        end_date=end_date,
        items=_build_breakdown(occurrences, by="classification"),
    )


def build_stats_by_mental_effort(
    db: Session, start_date: date, end_date: date
) -> ProductivityStatsResponse:
    occurrences = _get_occurrences_between(db, start_date, end_date)
    return ProductivityStatsResponse(
        start_date=start_date,
        end_date=end_date,
        items=_build_breakdown(occurrences, by="mental_effort"),
    )


def build_stats_by_time_requirement(
    db: Session, start_date: date, end_date: date
) -> ProductivityStatsResponse:
    occurrences = _get_occurrences_between(db, start_date, end_date)
    return ProductivityStatsResponse(
        start_date=start_date,
        end_date=end_date,
        items=_build_breakdown(occurrences, by="time_requirement"),
    )


def build_stats_by_impact(
    db: Session, start_date: date, end_date: date
) -> ProductivityStatsResponse:
    occurrences = _get_occurrences_between(db, start_date, end_date)
    return ProductivityStatsResponse(
        start_date=start_date,
        end_date=end_date,
        items=_build_breakdown(occurrences, by="impact"),
    )


def build_dashboard(db: Session, reference_date: date) -> ProductivityDashboard:
    today = build_day_summary(db, reference_date)
    recent_start = reference_date - timedelta(days=6)
    history = list_history(db, start_date=recent_start, end_date=reference_date).rows
    period_report = build_period_report(
        db,
        start_date=recent_start,
        end_date=reference_date,
        label="Últimos 7 dias",
    )
    return ProductivityDashboard(
        today=today,
        recent_days=history,
        recent_classification_stats=period_report.classification_stats,
        recent_mental_effort_stats=period_report.mental_effort_stats,
        recent_time_stats=period_report.time_stats,
        recent_impact_stats=period_report.impact_stats,
    )
