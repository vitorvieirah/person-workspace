from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
import enum


class IncomeType(str, enum.Enum):
    FIXA = "FIXA"
    VARIAVEL = "VARIAVEL"


class PaymentStatus(str, enum.Enum):
    PAGO = "PAGO"
    PENDENTE = "PENDENTE"


def _now_utc() -> datetime:
    return datetime.utcnow()


class MonthPeriod(Base):
    __tablename__ = "month_periods"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    __table_args__ = (
        UniqueConstraint("year", "month", name="uq_month_periods_year_month"),
        CheckConstraint("month BETWEEN 1 AND 12", name="ck_month_periods_month_valid"),
        Index("ix_month_periods_year_month", "year", "month"),
    )

    incomes: Mapped[list["IncomeEntry"]] = relationship(back_populates="period", cascade="all, delete-orphan")
    variable_expenses: Mapped[list["VariableExpense"]] = relationship(back_populates="period", cascade="all, delete-orphan")
    fixed_expense_instances: Mapped[list["FixedExpenseInstance"]] = relationship(
        back_populates="period", cascade="all, delete-orphan"
    )


class ExpenseCategory(Base):
    __tablename__ = "expense_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    color: Mapped[str | None] = mapped_column(String(7), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)

    variable_expenses: Mapped[list["VariableExpense"]] = relationship(back_populates="category")


class IncomeEntry(Base):
    __tablename__ = "income_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("month_periods.id", ondelete="RESTRICT"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    income_type: Mapped[IncomeType] = mapped_column(Enum(IncomeType), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_income_entries_amount_non_negative"),
        Index("ix_income_entries_period_id", "period_id"),
    )

    period: Mapped["MonthPeriod"] = relationship(back_populates="incomes")


class RecurringExpense(Base):
    __tablename__ = "recurring_expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    default_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    started_at: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    ended_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    __table_args__ = (
        CheckConstraint("default_amount >= 0", name="ck_recurring_expenses_amount_non_negative"),
    )

    instances: Mapped[list["FixedExpenseInstance"]] = relationship(
        back_populates="recurring_expense", cascade="all, delete-orphan"
    )


class FixedExpenseInstance(Base):
    __tablename__ = "fixed_expense_instances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("month_periods.id", ondelete="RESTRICT"), nullable=False
    )
    recurring_expense_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("recurring_expenses.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    payment_status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), default=PaymentStatus.PENDENTE, nullable=False
    )
    paid_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "period_id", "recurring_expense_id",
            name="uq_fixed_expense_instances_period_recurring",
        ),
        CheckConstraint("amount >= 0", name="ck_fixed_expense_instances_amount_non_negative"),
        Index("ix_fixed_expense_instances_period_id", "period_id"),
        Index("ix_fixed_expense_instances_recurring_id", "recurring_expense_id"),
    )

    period: Mapped["MonthPeriod"] = relationship(back_populates="fixed_expense_instances")
    recurring_expense: Mapped["RecurringExpense"] = relationship(back_populates="instances")


class VariableExpense(Base):
    __tablename__ = "variable_expenses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("month_periods.id", ondelete="RESTRICT"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("expense_categories.id", ondelete="RESTRICT"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now_utc, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_now_utc, onupdate=_now_utc, nullable=False
    )

    __table_args__ = (
        CheckConstraint("amount >= 0", name="ck_variable_expenses_amount_non_negative"),
        Index("ix_variable_expenses_period_id", "period_id"),
        Index("ix_variable_expenses_category_id", "category_id"),
    )

    period: Mapped["MonthPeriod"] = relationship(back_populates="variable_expenses")
    category: Mapped["ExpenseCategory"] = relationship(back_populates="variable_expenses")
