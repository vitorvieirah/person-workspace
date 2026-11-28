from __future__ import annotations

import enum
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, Index, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _now_utc() -> datetime:
    return datetime.utcnow()


def _enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    return [item.value for item in enum_cls]


class WeeklyReportStatus(str, enum.Enum):
    PENDENTE_FINALIZACAO = "Pendente de finalização"
    FINALIZADO = "Finalizado"


class WeeklyReportMood(str, enum.Enum):
    VERY_BAD = "very_bad"
    BAD = "bad"
    NEUTRAL = "neutral"
    GOOD = "good"
    GREAT = "great"


class WeeklyReport(Base):
    __tablename__ = "weekly_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    week_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    week_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[WeeklyReportStatus] = mapped_column(
        Enum(
            WeeklyReportStatus,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="weeklyreportstatus",
        ),
        nullable=False,
        default=WeeklyReportStatus.PENDENTE_FINALIZACAO,
    )
    mood: Mapped[WeeklyReportMood | None] = mapped_column(
        Enum(
            WeeklyReportMood,
            values_callable=_enum_values,
            native_enum=False,
            validate_strings=True,
            name="weeklyreportmood",
        ),
        nullable=True,
    )
    general_summary: Mapped[str | None] = mapped_column(String(4000), nullable=True)
    snapshot_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=_now_utc,
        onupdate=_now_utc,
        nullable=False,
    )
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "week_start_date",
            "week_end_date",
            name="uq_weekly_reports_period",
        ),
        CheckConstraint(
            "week_end_date >= week_start_date",
            name="ck_weekly_reports_period_order",
        ),
        Index("ix_weekly_reports_start_date", "week_start_date"),
        Index("ix_weekly_reports_status", "status"),
        Index("ix_weekly_reports_created_at", "created_at"),
    )
