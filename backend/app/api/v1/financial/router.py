from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app import services as svc
from app.schemas.financial import (
    ExpenseCategoryCreate,
    ExpenseCategoryRead,
    ExpenseCategoryUpdate,
    FixedExpenseInstancePaymentUpdate,
    FixedExpenseInstanceRead,
    FixedExpenseInstanceUpdate,
    IncomeEntryCreate,
    IncomeEntryRead,
    IncomeEntryUpdate,
    MonthPeriodRead,
    MonthPeriodSummary,
    RecurringExpenseCreate,
    RecurringExpenseRead,
    RecurringExpenseUpdate,
    VariableExpenseCreate,
    VariableExpenseRead,
    VariableExpenseUpdate,
)

router = APIRouter(prefix="/financial", tags=["financial"])


# ======================================================================
# Helpers
# ======================================================================

def _jsonize(obj: Any) -> Any:
    """Recursively convert Decimal/date in a Pydantic dict structure so JSON serializes cleanly."""
    from datetime import date, datetime
    from decimal import Decimal
    if isinstance(obj, dict):
        return {k: _jsonize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_jsonize(v) for v in obj]
    if isinstance(obj, Decimal):
        return f"{obj:.2f}"
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    return obj


# ======================================================================
# Periods
# ======================================================================

@router.get("/periods/current", response_model=MonthPeriodSummary)
def get_current_period_summary(db: Session = Depends(get_db)):
    period = svc.get_or_create_current_period(db)
    summary = svc.build_period_summary(db, period)
    return _jsonize(summary.model_dump())


@router.get("/periods/list", response_model=list[MonthPeriodRead])
def list_periods(db: Session = Depends(get_db)):
    return svc.list_periods(db)


@router.get("/periods/{period_id}/summary", response_model=MonthPeriodSummary)
def get_period_summary_by_id(period_id: int, db: Session = Depends(get_db)):
    period = svc.get_period_by_id(db, period_id)
    if period is None:
        raise HTTPException(status_code=404, detail="Período não encontrado")
    summary = svc.build_period_summary(db, period)
    return _jsonize(summary.model_dump())


# ======================================================================
# Categories
# ======================================================================

@router.get("/categories", response_model=list[ExpenseCategoryRead])
def list_categories(only_active: bool = True, db: Session = Depends(get_db)):
    return svc.list_categories(db, only_active=only_active)


@router.post(
    "/categories",
    response_model=ExpenseCategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_category(data: ExpenseCategoryCreate, db: Session = Depends(get_db)):
    return svc.create_category(db, data)


@router.put("/categories/{category_id}", response_model=ExpenseCategoryRead)
def update_category(
    category_id: int, data: ExpenseCategoryUpdate, db: Session = Depends(get_db)
):
    return svc.update_category(db, category_id, data)


@router.delete("/categories/{category_id}", response_model=ExpenseCategoryRead)
def deactivate_category(category_id: int, db: Session = Depends(get_db)):
    return svc.deactivate_category(db, category_id)


# ======================================================================
# Incomes
# ======================================================================

@router.get("/periods/{period_id}/incomes", response_model=list[IncomeEntryRead])
def list_incomes(period_id: int, db: Session = Depends(get_db)):
    rows = svc.list_incomes(db, period_id)
    return [_jsonize(IncomeEntryRead.model_validate(r).model_dump()) for r in rows]


@router.post("/incomes", response_model=IncomeEntryRead, status_code=status.HTTP_201_CREATED)
def create_income(data: IncomeEntryCreate, db: Session = Depends(get_db)):
    r = svc.create_income(db, data)
    return _jsonize(IncomeEntryRead.model_validate(r).model_dump())


@router.put("/incomes/{entry_id}", response_model=IncomeEntryRead)
def update_income(
    entry_id: int, data: IncomeEntryUpdate, db: Session = Depends(get_db)
):
    r = svc.update_income(db, entry_id, data)
    return _jsonize(IncomeEntryRead.model_validate(r).model_dump())


@router.delete("/incomes/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_income(entry_id: int, db: Session = Depends(get_db)):
    svc.delete_income(db, entry_id)
    return None


# ======================================================================
# Variable Expenses
# ======================================================================

@router.get(
    "/periods/{period_id}/variable-expenses",
    response_model=list[VariableExpenseRead],
)
def list_variable_expenses(period_id: int, db: Session = Depends(get_db)):
    rows = svc.list_variable_expenses(db, period_id)
    return [_jsonize(VariableExpenseRead.model_validate(r).model_dump()) for r in rows]


@router.post(
    "/variable-expenses",
    response_model=VariableExpenseRead,
    status_code=status.HTTP_201_CREATED,
)
def create_variable_expense(data: VariableExpenseCreate, db: Session = Depends(get_db)):
    r = svc.create_variable_expense(db, data)
    return _jsonize(VariableExpenseRead.model_validate(r).model_dump())


@router.put("/variable-expenses/{entry_id}", response_model=VariableExpenseRead)
def update_variable_expense(
    entry_id: int, data: VariableExpenseUpdate, db: Session = Depends(get_db)
):
    r = svc.update_variable_expense(db, entry_id, data)
    return _jsonize(VariableExpenseRead.model_validate(r).model_dump())


@router.delete(
    "/variable-expenses/{entry_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_variable_expense(entry_id: int, db: Session = Depends(get_db)):
    svc.delete_variable_expense(db, entry_id)
    return None


# ======================================================================
# Recurring Expenses
# ======================================================================

@router.get("/recurring-expenses", response_model=list[RecurringExpenseRead])
def list_recurring_expenses(include_inactive: bool = True, db: Session = Depends(get_db)):
    return svc.list_recurring_expenses(db, include_inactive=include_inactive)


@router.post(
    "/recurring-expenses",
    response_model=RecurringExpenseRead,
    status_code=status.HTTP_201_CREATED,
)
def create_recurring_expense(data: RecurringExpenseCreate, db: Session = Depends(get_db)):
    return svc.create_recurring_expense(db, data)


@router.put("/recurring-expenses/{re_id}", response_model=RecurringExpenseRead)
def update_recurring_expense(
    re_id: int, data: RecurringExpenseUpdate, db: Session = Depends(get_db)
):
    return svc.update_recurring_expense(db, re_id, data)


@router.delete("/recurring-expenses/{re_id}", response_model=RecurringExpenseRead)
def deactivate_recurring_expense(re_id: int, db: Session = Depends(get_db)):
    """Soft-delete: marca como inativa e define ended_at = hoje."""
    return svc.deactivate_recurring_expense(db, re_id)


# ======================================================================
# Fixed Expense Instances (per month)
# ======================================================================

@router.get(
    "/periods/{period_id}/fixed-expenses",
    response_model=list[FixedExpenseInstanceRead],
)
def list_fixed_expenses(period_id: int, db: Session = Depends(get_db)):
    rows = svc.list_fixed_expense_instances(db, period_id)
    return [_jsonize(r.model_dump()) for r in rows]


@router.put(
    "/fixed-expenses/{instance_id}",
    response_model=FixedExpenseInstanceRead,
)
def update_fixed_expense(
    instance_id: int, data: FixedExpenseInstanceUpdate, db: Session = Depends(get_db)
):
    r = svc.update_fixed_instance(db, instance_id, data)
    # load related for return
    loaded = svc.list_fixed_expense_instances(db, r.period_id)
    for row in loaded:
        if row.id == instance_id:
            return _jsonize(row.model_dump())
    raise HTTPException(status_code=500, detail="Erro ao retornar dado atualizado")


@router.patch(
    "/fixed-expenses/{instance_id}/status",
    response_model=FixedExpenseInstanceRead,
)
def set_fixed_expense_status(
    instance_id: int,
    data: FixedExpenseInstancePaymentUpdate,
    db: Session = Depends(get_db),
):
    r = svc.set_fixed_instance_payment_status(db, instance_id, data)
    loaded = svc.list_fixed_expense_instances(db, r.period_id)
    for row in loaded:
        if row.id == instance_id:
            return _jsonize(row.model_dump())
    raise HTTPException(status_code=500, detail="Erro ao retornar dado atualizado")


@router.get("/periods/{year}/{month}", response_model=MonthPeriodSummary)
def get_period_summary(year: int, month: int, db: Session = Depends(get_db)):
    period = svc.get_or_create_period_by_ym(db, year, month)
    summary = svc.build_period_summary(db, period)
    return _jsonize(summary.model_dump())
