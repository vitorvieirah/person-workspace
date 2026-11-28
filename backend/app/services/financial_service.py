from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime
from decimal import Decimal
from typing import Iterable, Sequence

from fastapi import HTTPException
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.financial import (
    ExpenseCategory,
    FixedExpenseInstance,
    IncomeEntry,
    IncomeType,
    MonthPeriod,
    PaymentStatus,
    RecurringExpense,
    VariableExpense,
)
from app.schemas.financial import (
    ZERO,
    ExpenseCategoryCreate,
    ExpenseCategoryUpdate,
    FixedExpenseInstancePaymentUpdate,
    FixedExpenseInstanceRead,
    FixedExpenseInstanceUpdate,
    IncomeEntryCreate,
    IncomeEntryUpdate,
    MonthPeriodCreate,
    MonthPeriodRead,
    MonthPeriodSummary,
    RecurringExpenseCreate,
    RecurringExpenseUpdate,
    VariableExpenseCreate,
    VariableExpenseUpdate,
    _round_money,
)


# ============================================================
# Helpers
# ============================================================

def _first_day(year: int, month: int) -> date:
    return date(year, month, 1)


def _last_day(year: int, month: int) -> date:
    return date(year, month, monthrange(year, month)[1])


def _date_belongs_to_period(d: date, year: int, month: int) -> bool:
    return d.year == year and d.month == month


def _sum_amount(rows: Iterable) -> Decimal:
    total = ZERO
    for r in rows:
        amt = getattr(r, "amount", ZERO)
        if amt is None:
            continue
        total += Decimal(str(amt))
    return _round_money(total)


def _raise_404(msg: str) -> None:
    raise HTTPException(status_code=404, detail=msg)


# ============================================================
# Period
# ============================================================

def _create_period(db: Session, year: int, month: int, notes: str | None = None) -> MonthPeriod:
    p = MonthPeriod(year=year, month=month, notes=notes)
    db.add(p)
    db.flush()
    _ensure_fixed_instances_for_period(db, p)
    db.commit()
    db.refresh(p)
    return p


def get_or_create_period_by_ym(db: Session, year: int, month: int) -> MonthPeriod:
    stmt = select(MonthPeriod).where(
        MonthPeriod.year == year, MonthPeriod.month == month
    )
    p = db.execute(stmt).scalar_one_or_none()
    if p is None:
        p = _create_period(db, year, month)
    else:
        _ensure_fixed_instances_for_period(db, p)
        db.commit()
        db.refresh(p)
    return p


def get_or_create_current_period(db: Session) -> MonthPeriod:
    today = date.today()
    return get_or_create_period_by_ym(db, today.year, today.month)


def get_period_by_id(db: Session, period_id: int) -> MonthPeriod | None:
    return db.get(MonthPeriod, period_id)


def list_periods(db: Session) -> list[MonthPeriodRead]:
    stmt = select(MonthPeriod).order_by(MonthPeriod.year.desc(), MonthPeriod.month.desc())
    rows = db.execute(stmt).scalars().all()
    return [MonthPeriodRead.model_validate(r) for r in rows]


def create_period(db: Session, data: MonthPeriodCreate) -> MonthPeriod:
    existing = db.execute(
        select(MonthPeriod).where(
            MonthPeriod.year == data.year, MonthPeriod.month == data.month
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing
    return _create_period(db, data.year, data.month, data.notes)


# ============================================================
# Categories
# ============================================================

def list_categories(db: Session, only_active: bool = True) -> list[ExpenseCategory]:
    stmt = select(ExpenseCategory)
    if only_active:
        stmt = stmt.where(ExpenseCategory.is_active.is_(True))
    stmt = stmt.order_by(ExpenseCategory.name.asc())
    return db.execute(stmt).scalars().all()


def create_category(db: Session, data: ExpenseCategoryCreate) -> ExpenseCategory:
    existing = db.execute(
        select(ExpenseCategory).where(func.lower(ExpenseCategory.name) == data.name.lower())
    ).scalar_one_or_none()
    if existing is not None:
        existing.is_active = True
        if data.color is not None:
            existing.color = data.color
        db.commit()
        db.refresh(existing)
        return existing
    c = ExpenseCategory(**data.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def update_category(db: Session, category_id: int, data: ExpenseCategoryUpdate) -> ExpenseCategory:
    c = db.get(ExpenseCategory, category_id)
    if c is None:
        _raise_404("Categoria não encontrada")
    upd = data.model_dump(exclude_unset=True)
    for k, v in upd.items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return c


def deactivate_category(db: Session, category_id: int) -> ExpenseCategory:
    c = db.get(ExpenseCategory, category_id)
    if c is None:
        _raise_404("Categoria não encontrada")
    if c.is_active is False:
        return c
    has_uses = db.execute(
        select(func.count())
        .select_from(VariableExpense)
        .where(VariableExpense.category_id == category_id)
    ).scalar_one()
    if has_uses:
        c.is_active = False
        db.commit()
        db.refresh(c)
        return c
    db.delete(c)
    db.commit()
    return c


# ============================================================
# Recurring Expenses
# ============================================================

def list_recurring_expenses(db: Session, include_inactive: bool = True) -> list[RecurringExpense]:
    stmt = select(RecurringExpense)
    if not include_inactive:
        stmt = stmt.where(RecurringExpense.is_active.is_(True))
    stmt = stmt.order_by(RecurringExpense.description.asc())
    return db.execute(stmt).scalars().all()


def get_recurring_expense(db: Session, re_id: int) -> RecurringExpense:
    r = db.get(RecurringExpense, re_id)
    if r is None:
        _raise_404("Despesa recorrente não encontrada")
    return r


def create_recurring_expense(db: Session, data: RecurringExpenseCreate) -> RecurringExpense:
    payload = data.model_dump()
    if payload.get("started_at") is None:
        payload["started_at"] = date.today()
    r = RecurringExpense(**payload)
    db.add(r)
    db.flush()
    for period in db.execute(select(MonthPeriod)).scalars().all():
        if _recurring_covers_period(r, period.year, period.month):
            _upsert_fixed_instance(db, period.id, r)
    db.commit()
    db.refresh(r)
    return r


def update_recurring_expense(
    db: Session, re_id: int, data: RecurringExpenseUpdate
) -> RecurringExpense:
    r = get_recurring_expense(db, re_id)
    upd = data.model_dump(exclude_unset=True)
    for k, v in upd.items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    return r


def deactivate_recurring_expense(db: Session, re_id: int) -> RecurringExpense:
    r = get_recurring_expense(db, re_id)
    r.is_active = False
    if r.ended_at is None:
        r.ended_at = date.today()
    db.commit()
    db.refresh(r)
    return r


def _recurring_covers_period(r: RecurringExpense, year: int, month: int) -> bool:
    if not r.is_active:
        return False
    start = r.started_at or _first_day(year, month)
    period_start = _first_day(year, month)
    if start > _last_day(year, month):
        return False
    if r.ended_at is not None and r.ended_at < period_start:
        return False
    return True


# ============================================================
# Fixed Expense Instances
# ============================================================

def _ensure_fixed_instances_for_period(db: Session, period: MonthPeriod) -> None:
    stmt = select(RecurringExpense)
    for r in db.execute(stmt).scalars().all():
        if _recurring_covers_period(r, period.year, period.month):
            _upsert_fixed_instance(db, period.id, r)


def _upsert_fixed_instance(
    db: Session, period_id: int, recurring: RecurringExpense
) -> FixedExpenseInstance:
    stmt = select(FixedExpenseInstance).where(
        FixedExpenseInstance.period_id == period_id,
        FixedExpenseInstance.recurring_expense_id == recurring.id,
    )
    existing = db.execute(stmt).scalar_one_or_none()
    if existing is not None:
        return existing
    instance = FixedExpenseInstance(
        period_id=period_id,
        recurring_expense_id=recurring.id,
        amount=recurring.default_amount,
        payment_status=PaymentStatus.PENDENTE,
        due_date=_default_due_date(recurring, period_id, db),
    )
    db.add(instance)
    return instance


def _default_due_date(
    recurring: RecurringExpense, period_id: int, db: Session
) -> date | None:
    period = db.get(MonthPeriod, period_id)
    if period is None:
        return None
    return _last_day(period.year, period.month)


def list_fixed_expense_instances(
    db: Session, period_id: int
) -> list[FixedExpenseInstanceRead]:
    period = get_period_by_id(db, period_id)
    if period is None:
        _raise_404("Período não encontrado")
    _ensure_fixed_instances_for_period(db, period)
    db.commit()
    stmt = (
        select(FixedExpenseInstance)
        .options(selectinload(FixedExpenseInstance.recurring_expense))
        .where(FixedExpenseInstance.period_id == period_id)
        .order_by(
            FixedExpenseInstance.due_date.is_(None).asc(),
            FixedExpenseInstance.due_date.asc(),
            FixedExpenseInstance.id.asc(),
        )
    )
    rows = db.execute(stmt).scalars().all()
    result = []
    for row in rows:
        data = {
            "id": row.id,
            "period_id": row.period_id,
            "recurring_expense_id": row.recurring_expense_id,
            "description": row.recurring_expense.description,
            "amount": row.amount,
            "due_date": row.due_date,
            "payment_status": row.payment_status,
            "paid_at": row.paid_at,
            "notes": row.notes,
            "is_active": row.recurring_expense.is_active,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }
        result.append(FixedExpenseInstanceRead.model_validate(data))
    return result


def get_fixed_instance(db: Session, instance_id: int) -> FixedExpenseInstance:
    row = db.get(FixedExpenseInstance, instance_id)
    if row is None:
        _raise_404("Ocorrência de despesa fixa não encontrada")
    return row


def update_fixed_instance(
    db: Session, instance_id: int, data: FixedExpenseInstanceUpdate
) -> FixedExpenseInstance:
    row = get_fixed_instance(db, instance_id)
    upd = data.model_dump(exclude_unset=True)
    for k, v in upd.items():
        setattr(row, k, v)
    db.commit()
    db.refresh(row)
    return row


def set_fixed_instance_payment_status(
    db: Session, instance_id: int, data: FixedExpenseInstancePaymentUpdate
) -> FixedExpenseInstance:
    row = get_fixed_instance(db, instance_id)
    row.payment_status = data.payment_status
    if data.payment_status == PaymentStatus.PAGO:
        if row.paid_at is None:
            row.paid_at = date.today()
    else:
        row.paid_at = None
    db.commit()
    db.refresh(row)
    return row


# ============================================================
# Incomes
# ============================================================

def _validate_entry_date_in_period(
    db: Session, entry_date: date, period_id: int | None = None,
    period_ym: tuple[int, int] | None = None,
) -> None:
    if period_id is not None:
        period = get_period_by_id(db, period_id)
        if period is None:
            _raise_404("Período não encontrado")
        year, month = period.year, period.month
    elif period_ym is not None:
        year, month = period_ym
    else:
        raise ValueError("period_id or period_ym required")
    if not _date_belongs_to_period(entry_date, year, month):
        raise HTTPException(
            status_code=422,
            detail=f"A data ({entry_date.isoformat()}) não pertence ao período {month:02d}/{year}.",
        )


def list_incomes(db: Session, period_id: int) -> list[IncomeEntry]:
    period = get_period_by_id(db, period_id)
    if period is None:
        _raise_404("Período não encontrado")
    stmt = (
        select(IncomeEntry)
        .where(IncomeEntry.period_id == period_id)
        .order_by(IncomeEntry.entry_date.desc(), IncomeEntry.id.desc())
    )
    return db.execute(stmt).scalars().all()


def get_income(db: Session, entry_id: int) -> IncomeEntry:
    r = db.get(IncomeEntry, entry_id)
    if r is None:
        _raise_404("Entrada não encontrada")
    return r


def create_income(db: Session, data: IncomeEntryCreate) -> IncomeEntry:
    _validate_entry_date_in_period(db, data.entry_date, period_id=data.period_id)
    entry = IncomeEntry(**data.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def update_income(db: Session, entry_id: int, data: IncomeEntryUpdate) -> IncomeEntry:
    r = get_income(db, entry_id)
    upd = data.model_dump(exclude_unset=True)
    new_date = upd.get("entry_date") or r.entry_date
    period_id = r.period_id
    _validate_entry_date_in_period(db, new_date, period_id=period_id)
    for k, v in upd.items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    return r


def delete_income(db: Session, entry_id: int) -> None:
    r = get_income(db, entry_id)
    db.delete(r)
    db.commit()


# ============================================================
# Variable Expenses
# ============================================================

def list_variable_expenses(db: Session, period_id: int) -> list[VariableExpense]:
    period = get_period_by_id(db, period_id)
    if period is None:
        _raise_404("Período não encontrado")
    stmt = (
        select(VariableExpense)
        .options(selectinload(VariableExpense.category))
        .where(VariableExpense.period_id == period_id)
        .order_by(VariableExpense.expense_date.desc(), VariableExpense.id.desc())
    )
    return db.execute(stmt).scalars().all()


def get_variable_expense(db: Session, entry_id: int) -> VariableExpense:
    r = db.get(VariableExpense, entry_id)
    if r is None:
        _raise_404("Gasto variável não encontrado")
    return r


def create_variable_expense(db: Session, data: VariableExpenseCreate) -> VariableExpense:
    _validate_entry_date_in_period(db, data.expense_date, period_id=data.period_id)
    if db.get(ExpenseCategory, data.category_id) is None:
        raise HTTPException(status_code=422, detail="Categoria inválida")
    e = VariableExpense(**data.model_dump())
    db.add(e)
    db.commit()
    db.refresh(e)
    # reload with category
    return db.execute(
        select(VariableExpense)
        .options(selectinload(VariableExpense.category))
        .where(VariableExpense.id == e.id)
    ).scalar_one()


def update_variable_expense(
    db: Session, entry_id: int, data: VariableExpenseUpdate
) -> VariableExpense:
    r = get_variable_expense(db, entry_id)
    upd = data.model_dump(exclude_unset=True)
    new_date = upd.get("expense_date") or r.expense_date
    _validate_entry_date_in_period(db, new_date, period_id=r.period_id)
    if "category_id" in upd:
        if db.get(ExpenseCategory, upd["category_id"]) is None:
            raise HTTPException(status_code=422, detail="Categoria inválida")
    for k, v in upd.items():
        setattr(r, k, v)
    db.commit()
    db.refresh(r)
    return db.execute(
        select(VariableExpense)
        .options(selectinload(VariableExpense.category))
        .where(VariableExpense.id == r.id)
    ).scalar_one()


def delete_variable_expense(db: Session, entry_id: int) -> None:
    r = get_variable_expense(db, entry_id)
    db.delete(r)
    db.commit()


# ============================================================
# Summary / Financial Indicators
# ============================================================

def build_period_summary(db: Session, period: MonthPeriod) -> MonthPeriodSummary:
    _ensure_fixed_instances_for_period(db, period)
    db.commit()

    incomes: Sequence[IncomeEntry] = list_incomes(db, period.id)
    fixed_instances_stmt = select(FixedExpenseInstance).where(
        FixedExpenseInstance.period_id == period.id
    )
    fixed_instances: Sequence[FixedExpenseInstance] = (
        db.execute(fixed_instances_stmt).scalars().all()
    )
    variable_expenses: Sequence[VariableExpense] = list_variable_expenses(db, period.id)

    fixed_incomes = [i for i in incomes if i.income_type == IncomeType.FIXA]
    variable_incomes = [i for i in incomes if i.income_type == IncomeType.VARIAVEL]

    total_fixed_incomes = _sum_amount(fixed_incomes)
    total_variable_incomes = _sum_amount(variable_incomes)
    total_incomes = _round_money(total_fixed_incomes + total_variable_incomes)

    paid_fixed = [f for f in fixed_instances if f.payment_status == PaymentStatus.PAGO]
    pending_fixed = [f for f in fixed_instances if f.payment_status == PaymentStatus.PENDENTE]
    total_fixed_expenses = _sum_amount(fixed_instances)
    total_fixed_paid = _sum_amount(paid_fixed)
    total_fixed_pending = _sum_amount(pending_fixed)
    fixed_paid_count = len(paid_fixed)
    fixed_pending_count = len(pending_fixed)

    balance_after_fixed = _round_money(total_incomes - total_fixed_expenses)

    total_variable_expenses = _sum_amount(variable_expenses)
    total_expenses = _round_money(total_fixed_expenses + total_variable_expenses)
    available_balance = _round_money(total_incomes - total_expenses)

    # category breakdown
    category_map: dict[int, dict] = {}
    for v in variable_expenses:
        cat = category_map.setdefault(
            v.category_id,
            {
                "id": v.category_id,
                "name": v.category.name if v.category else "Sem categoria",
                "color": v.category.color if v.category else None,
                "amount": ZERO,
            },
        )
        cat["amount"] = _round_money(Decimal(str(cat["amount"])) + Decimal(str(v.amount)))

    breakdown = list(category_map.values())
    if total_variable_expenses > ZERO:
        for item in breakdown:
            pct = (Decimal(str(item["amount"])) / total_variable_expenses) * Decimal("100")
            item["percentage"] = float(_round_money(pct))
            item["amount"] = str(item["amount"])
    else:
        for item in breakdown:
            item["percentage"] = 0.0
            item["amount"] = str(item["amount"])
    breakdown.sort(key=lambda x: Decimal(x["amount"]), reverse=True)

    return MonthPeriodSummary(
        period=MonthPeriodRead.model_validate(period),
        total_incomes=total_incomes,
        total_fixed_incomes=total_fixed_incomes,
        total_variable_incomes=total_variable_incomes,
        total_fixed_expenses=total_fixed_expenses,
        total_fixed_expenses_paid=total_fixed_paid,
        total_fixed_expenses_pending=total_fixed_pending,
        fixed_expenses_paid_count=fixed_paid_count,
        fixed_expenses_pending_count=fixed_pending_count,
        balance_after_fixed_expenses=balance_after_fixed,
        total_variable_expenses=total_variable_expenses,
        total_expenses=total_expenses,
        available_balance=available_balance,
        variable_expenses_by_category=breakdown,
    )
