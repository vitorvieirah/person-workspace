from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.financial import IncomeType, PaymentStatus


ZERO = Decimal("0.00")


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"))


class AmountMixin:
    @field_validator("amount", check_fields=False)
    @classmethod
    def _amount_non_negative(cls, v: Decimal) -> Decimal:
        if v is None:
            raise ValueError("Valor é obrigatório")
        v = Decimal(str(v))
        if v < ZERO:
            raise ValueError("Valor não pode ser negativo")
        return _round_money(v)


# ---------- Month Period ----------

class MonthPeriodBase(BaseModel):
    year: int = Field(..., ge=2000, le=2100, description="Ano do período")
    month: int = Field(..., ge=1, le=12, description="Mês do período (1-12)")
    notes: Optional[str] = Field(None, max_length=500)


class MonthPeriodCreate(MonthPeriodBase):
    pass


class MonthPeriodRead(MonthPeriodBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class MonthPeriodSummary(BaseModel):
    period: MonthPeriodRead

    total_incomes: Decimal
    total_fixed_incomes: Decimal
    total_variable_incomes: Decimal

    total_fixed_expenses: Decimal
    total_fixed_expenses_paid: Decimal
    total_fixed_expenses_pending: Decimal
    fixed_expenses_paid_count: int
    fixed_expenses_pending_count: int

    balance_after_fixed_expenses: Decimal

    total_variable_expenses: Decimal
    total_expenses: Decimal

    available_balance: Decimal

    variable_expenses_by_category: list[dict]  # [{id, name, color, amount, percentage}]

    @field_validator(
        "total_incomes", "total_fixed_incomes", "total_variable_incomes",
        "total_fixed_expenses", "total_fixed_expenses_paid",
        "total_fixed_expenses_pending", "balance_after_fixed_expenses",
        "total_variable_expenses", "total_expenses", "available_balance",
        mode="before", check_fields=False,
    )
    @classmethod
    def _normalize_decimals(cls, v):
        return _round_money(Decimal(str(v)))


# ---------- Categories ----------

class ExpenseCategoryBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    color: Optional[str] = Field(None, max_length=7, pattern=r"^#[0-9a-fA-F]{6}$")


class ExpenseCategoryCreate(ExpenseCategoryBase):
    is_active: bool = True


class ExpenseCategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=80)
    color: Optional[str] = Field(None, max_length=7, pattern=r"^#[0-9a-fA-F]{6}$")
    is_active: Optional[bool] = None


class ExpenseCategoryRead(ExpenseCategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime


# ---------- Income Entries ----------

class IncomeEntryBase(BaseModel):
    description: str = Field(..., min_length=2, max_length=200)
    amount: Decimal
    entry_date: date
    income_type: IncomeType
    notes: Optional[str] = Field(None, max_length=500)


class IncomeEntryCreate(IncomeEntryBase):
    period_id: int

    @model_validator(mode="after")
    def _validate_entry_date_in_period(self):
        if not (self.entry_date.year == 0 and self.entry_date.month == 0):
            # período será validado no service
            return self
        return self


class IncomeEntryUpdate(BaseModel, AmountMixin):
    description: Optional[str] = Field(None, min_length=2, max_length=200)
    amount: Optional[Decimal] = None
    entry_date: Optional[date] = None
    income_type: Optional[IncomeType] = None
    notes: Optional[str] = Field(None, max_length=500)


class IncomeEntryRead(IncomeEntryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    period_id: int
    created_at: datetime
    updated_at: datetime


# ---------- Recurring Expenses ----------

class RecurringExpenseBase(BaseModel):
    description: str = Field(..., min_length=2, max_length=200)
    default_amount: Decimal
    started_at: Optional[date] = None
    ended_at: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)


class RecurringExpenseCreate(RecurringExpenseBase, AmountMixin):
    pass


class RecurringExpenseUpdate(BaseModel, AmountMixin):
    description: Optional[str] = Field(None, min_length=2, max_length=200)
    default_amount: Optional[Decimal] = None
    started_at: Optional[date] = None
    ended_at: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None


class RecurringExpenseRead(RecurringExpenseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------- Fixed Expense Instances ----------

class FixedExpenseInstanceBase(BaseModel):
    amount: Decimal
    due_date: Optional[date] = None
    notes: Optional[str] = Field(None, max_length=500)


class FixedExpenseInstanceUpdate(FixedExpenseInstanceBase, AmountMixin):
    pass


class FixedExpenseInstancePaymentUpdate(BaseModel):
    payment_status: PaymentStatus


class FixedExpenseInstanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    period_id: int
    recurring_expense_id: int
    description: str
    amount: Decimal
    due_date: Optional[date] = None
    payment_status: PaymentStatus
    paid_at: Optional[date] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator("amount", mode="before", check_fields=False)
    @classmethod
    def _norm(cls, v):
        return _round_money(Decimal(str(v)))


# ---------- Variable Expenses ----------

class VariableExpenseBase(BaseModel):
    description: str = Field(..., min_length=2, max_length=200)
    amount: Decimal
    expense_date: date
    category_id: int
    notes: Optional[str] = Field(None, max_length=500)


class VariableExpenseCreate(VariableExpenseBase, AmountMixin):
    period_id: int


class VariableExpenseUpdate(BaseModel, AmountMixin):
    description: Optional[str] = Field(None, min_length=2, max_length=200)
    amount: Optional[Decimal] = None
    expense_date: Optional[date] = None
    category_id: Optional[int] = None
    notes: Optional[str] = Field(None, max_length=500)


class VariableExpenseRead(VariableExpenseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    period_id: int
    category: Optional[ExpenseCategoryRead] = None
    created_at: datetime
    updated_at: datetime
