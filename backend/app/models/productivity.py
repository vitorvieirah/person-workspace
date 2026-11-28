from datetime import date, datetime
from typing import Iterable
import enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _now_utc() -> datetime:
    return datetime.utcnow()


def _enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    return [item.value for item in enum_cls]


class TaskClassification(str, enum.Enum):
    REDUCAO = "Redução"
    INSUPLEMENTAL = "Insuplemental"
    IMPORTANTE = "Importante"


class TaskScore(str, enum.Enum):
    BAIXO = "Baixo"
    MEDIO = "Médio"
    ALTO = "Alto"


class TaskWeekday(str, enum.Enum):
    SEGUNDA = "Segunda"
    TERCA = "Terça"
    QUARTA = "Quarta"
    QUINTA = "Quinta"
    SEXTA = "Sexta"
    SABADO = "Sábado"
    DOMINGO = "Domingo"


class TaskStatus(str, enum.Enum):
    PENDENTE = "Pendente"
    CONCLUIDA = "Concluída"


TASK_SCORE_POINTS: dict[TaskScore, int] = {
    TaskScore.BAIXO: 1,
    TaskScore.MEDIO: 2,
    TaskScore.ALTO: 3,
}

TASK_WEEKDAY_TO_INDEX: dict[TaskWeekday, int] = {
    TaskWeekday.SEGUNDA: 0,
    TaskWeekday.TERCA: 1,
    TaskWeekday.QUARTA: 2,
    TaskWeekday.QUINTA: 3,
    TaskWeekday.SEXTA: 4,
    TaskWeekday.SABADO: 5,
    TaskWeekday.DOMINGO: 6,
}


def points_for_task_score(score: TaskScore) -> int:
    return TASK_SCORE_POINTS[score]


def total_task_points(
    mental_effort: TaskScore,
    time_requirement: TaskScore,
    impact: TaskScore,
) -> int:
    return (
        points_for_task_score(mental_effort)
        + points_for_task_score(time_requirement)
        + points_for_task_score(impact)
    )


class DailyProductivityTarget(Base):
    __tablename__ = "daily_productivity_targets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    target_points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("target_date", name="uq_daily_productivity_targets_date"),
        CheckConstraint("target_points >= 0", name="ck_daily_productivity_targets_non_negative"),
        Index("ix_daily_productivity_targets_date", "target_date"),
    )


class ProductivityTask(Base):
    __tablename__ = "productivity_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    classification: Mapped[TaskClassification] = mapped_column(
        Enum(
            TaskClassification,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivitytaskclassification",
        ),
        nullable=False,
    )
    weekday: Mapped[TaskWeekday] = mapped_column(
        Enum(
            TaskWeekday,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivitytaskweekday",
        ),
        nullable=False,
    )
    mental_effort: Mapped[TaskScore] = mapped_column(
        Enum(
            TaskScore,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivitytaskmentaleffort",
        ),
        nullable=False,
    )
    time_requirement: Mapped[TaskScore] = mapped_column(
        Enum(
            TaskScore,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivitytasktimerequirement",
        ),
        nullable=False,
    )
    impact: Mapped[TaskScore] = mapped_column(
        Enum(
            TaskScore,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivitytaskimpact",
        ),
        nullable=False,
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    occurrences: Mapped[list["ProductivityTaskOccurrence"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (
        Index("ix_productivity_tasks_weekday", "weekday"),
        Index("ix_productivity_tasks_active", "is_active"),
        Index("ix_productivity_tasks_start_date", "start_date"),
    )

    @property
    def points(self) -> int:
        return total_task_points(
            self.mental_effort,
            self.time_requirement,
            self.impact,
        )


class ProductivityTaskOccurrence(Base):
    __tablename__ = "productivity_task_occurrences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("productivity_tasks.id", ondelete="CASCADE"),
        nullable=False,
    )
    occurrence_date: Mapped[date] = mapped_column(Date, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    classification: Mapped[TaskClassification] = mapped_column(
        Enum(
            TaskClassification,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivityoccurrenceclassification",
        ),
        nullable=False,
    )
    mental_effort: Mapped[TaskScore] = mapped_column(
        Enum(
            TaskScore,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivityoccurrencementaleffort",
        ),
        nullable=False,
    )
    time_requirement: Mapped[TaskScore] = mapped_column(
        Enum(
            TaskScore,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivityoccurrencetimerequirement",
        ),
        nullable=False,
    )
    impact: Mapped[TaskScore] = mapped_column(
        Enum(
            TaskScore,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivityoccurrenceimpact",
        ),
        nullable=False,
    )
    status: Mapped[TaskStatus] = mapped_column(
        Enum(
            TaskStatus,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="productivityoccurrencestatus",
        ),
        nullable=False,
        default=TaskStatus.PENDENTE,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    task: Mapped[ProductivityTask] = relationship(back_populates="occurrences")

    __table_args__ = (
        UniqueConstraint("task_id", "occurrence_date", name="uq_productivity_occurrence_task_date"),
        Index("ix_productivity_occurrences_date", "occurrence_date"),
        Index("ix_productivity_occurrences_status", "status"),
        Index("ix_productivity_occurrences_date_status", "occurrence_date", "status"),
    )

    @property
    def points(self) -> int:
        return total_task_points(
            self.mental_effort,
            self.time_requirement,
            self.impact,
        )


def realized_points(tasks: Iterable[ProductivityTaskOccurrence]) -> int:
    return sum(task.points for task in tasks if task.status == TaskStatus.CONCLUIDA)
