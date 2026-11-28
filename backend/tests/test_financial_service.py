from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import Base
from app.models.financial import (
    ExpenseCategory,
    IncomeType,
    PaymentStatus,
)
from app import services as svc
from app.schemas.financial import (
    ExpenseCategoryCreate,
    FixedExpenseInstancePaymentUpdate,
    IncomeEntryCreate,
    RecurringExpenseCreate,
    VariableExpenseCreate,
)


D = Decimal


@pytest.fixture(scope="function")
def db() -> Session:
    engine = create_engine("sqlite:///:memory:", echo=False, future=True)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    session: Session = TestingSession()

    default_cats = [
        ("Alimentação", "#ef4444"),
        ("Transporte", "#3b82f6"),
        ("Lazer", "#8b5cf6"),
        ("Saúde", "#10b981"),
        ("Compras", "#f59e0b"),
        ("Moradia", "#6366f1"),
        ("Educação", "#0ea5e9"),
        ("Outros", "#6b7280"),
    ]
    for n, c in default_cats:
        session.add(ExpenseCategory(name=n, color=c, is_active=True))
    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)
        engine.dispose()


from sqlalchemy import select

# ... no change in imports

def _cat_by_name(db: Session, name: str) -> ExpenseCategory:
    stmt = select(ExpenseCategory).where(ExpenseCategory.name == name)
    return db.execute(stmt).scalar_one()


# ======================================================================
# Period logic
# ======================================================================

def test_current_period_is_created(db: Session):
    today = date.today()
    period = svc.get_or_create_current_period(db)
    assert period.year == today.year
    assert period.month == today.month


def test_open_period_does_not_erase_previous(db: Session):
    aug = svc.get_or_create_period_by_ym(db, 2026, 8)
    sep = svc.get_or_create_period_by_ym(db, 2026, 9)
    assert aug.id != sep.id
    assert (aug.year, aug.month) == (2026, 8)
    assert (sep.year, sep.month) == (2026, 9)


# ======================================================================
# Recurring expenses / fixed instances independence by month
# ======================================================================

def test_recurring_expense_generates_pending_instances_in_new_month(db: Session):
    re = svc.create_recurring_expense(
        db,
        RecurringExpenseCreate(
            description="Internet", default_amount=D("100.00"),
            started_at=date(2026, 8, 1),
        ),
    )
    aug = svc.get_or_create_period_by_ym(db, 2026, 8)
    instances_aug = svc.list_fixed_expense_instances(db, aug.id)
    assert len(instances_aug) == 1
    assert instances_aug[0].description == "Internet"
    assert instances_aug[0].payment_status == PaymentStatus.PENDENTE
    assert instances_aug[0].amount == D("100.00")


def test_payment_status_is_independent_by_month(db: Session):
    re = svc.create_recurring_expense(
        db,
        RecurringExpenseCreate(
            description="Aluguel", default_amount=D("1000.00"),
            started_at=date(2026, 8, 1),
        ),
    )
    aug = svc.get_or_create_period_by_ym(db, 2026, 8)
    sep = svc.get_or_create_period_by_ym(db, 2026, 9)

    aug_instances = svc.list_fixed_expense_instances(db, aug.id)
    assert len(aug_instances) == 1
    aug_instance = aug_instances[0]

    sep_instances = svc.list_fixed_expense_instances(db, sep.id)
    assert len(sep_instances) == 1
    sep_instance = sep_instances[0]
    assert aug_instance.id != sep_instance.id

    # paga agosto
    svc.set_fixed_instance_payment_status(
        db, aug_instance.id,
        FixedExpenseInstancePaymentUpdate(payment_status=PaymentStatus.PAGO),
    )

    aug_after = svc.list_fixed_expense_instances(db, aug.id)[0]
    sep_after = svc.list_fixed_expense_instances(db, sep.id)[0]

    assert aug_after.payment_status == PaymentStatus.PAGO
    assert sep_after.payment_status == PaymentStatus.PENDENTE
    assert sep_after.paid_at is None


def test_deactivate_recurring_expense_is_soft_delete(db: Session):
    re = svc.create_recurring_expense(
        db,
        RecurringExpenseCreate(
            description="Assinatura", default_amount=D("49.90"),
            started_at=date(2026, 7, 1),
        ),
    )
    svc.deactivate_recurring_expense(db, re.id)
    re_loaded = svc.get_recurring_expense(db, re.id)
    assert re_loaded.is_active is False
    assert re_loaded.ended_at is not None


# ======================================================================
# Calculations
# ======================================================================

def _seed_month(db: Session, year: int, month: int):
    period = svc.get_or_create_period_by_ym(db, year, month)

    # categorias
    cat_alim = _cat_by_name(db, "Alimentação")
    cat_lazer = _cat_by_name(db, "Lazer")
    cat_transp = _cat_by_name(db, "Transporte")

    # receitas
    svc.create_income(db, IncomeEntryCreate(
        period_id=period.id, description="Salário",
        amount=D("3000.00"),
        entry_date=date(year, month, 5), income_type=IncomeType.FIXA,
    ))
    svc.create_income(db, IncomeEntryCreate(
        period_id=period.id, description="Freelance",
        amount=D("800.50"),
        entry_date=date(year, month, 12), income_type=IncomeType.VARIAVEL,
    ))

    # despesas fixas
    re1 = svc.create_recurring_expense(db, RecurringExpenseCreate(
        description="Aluguel", default_amount=D("1000.00"),
        started_at=date(year, month, 1),
    ))
    svc.create_recurring_expense(db, RecurringExpenseCreate(
        description="Internet", default_amount=D("100.00"),
        started_at=date(year, month, 1),
    ))
    svc.create_recurring_expense(db, RecurringExpenseCreate(
        description="Mensalidade", default_amount=D("250.00"),
        started_at=date(year, month, 1),
    ))

    # ocorrências
    instances = svc.list_fixed_expense_instances(db, period.id)
    assert len(instances) == 3

    # marcar aluguel como pago
    aluguel = next(i for i in instances if i.description == "Aluguel")
    svc.set_fixed_instance_payment_status(
        db, aluguel.id,
        FixedExpenseInstancePaymentUpdate(payment_status=PaymentStatus.PAGO),
    )
    # marcar internet como pago
    internet = next(i for i in instances if i.description == "Internet")
    svc.set_fixed_instance_payment_status(
        db, internet.id,
        FixedExpenseInstancePaymentUpdate(payment_status=PaymentStatus.PAGO),
    )
    # mensalidade permanece pendente

    # variáveis
    svc.create_variable_expense(db, VariableExpenseCreate(
        period_id=period.id, description="Supermercado",
        amount=D("400.00"), expense_date=date(year, month, 10),
        category_id=cat_alim.id,
    ))
    svc.create_variable_expense(db, VariableExpenseCreate(
        period_id=period.id, description="Restaurante",
        amount=D("100.00"), expense_date=date(year, month, 20),
        category_id=cat_alim.id,
    ))
    svc.create_variable_expense(db, VariableExpenseCreate(
        period_id=period.id, description="Cinema",
        amount=D("60.00"), expense_date=date(year, month, 15),
        category_id=cat_lazer.id,
    ))
    svc.create_variable_expense(db, VariableExpenseCreate(
        period_id=period.id, description="Combustível",
        amount=D("140.00"), expense_date=date(year, month, 18),
        category_id=cat_transp.id,
    ))
    return period


def test_summary_calculations(db: Session):
    period = _seed_month(db, 2026, 8)
    summary = svc.build_period_summary(db, period)

    # Entradas
    assert summary.total_fixed_incomes == D("3000.00")
    assert summary.total_variable_incomes == D("800.50")
    assert summary.total_incomes == D("3800.50")

    # Fixas
    # Aluguel 1000 + Internet 100 + Mensalidade 250 = 1350
    assert summary.total_fixed_expenses == D("1350.00")
    assert summary.total_fixed_expenses_paid == D("1100.00")
    assert summary.total_fixed_expenses_pending == D("250.00")
    assert summary.fixed_expenses_paid_count == 2
    assert summary.fixed_expenses_pending_count == 1

    # Saldo após fixas: 3800.50 - 1350.00 = 2450.50
    assert summary.balance_after_fixed_expenses == D("2450.50")

    # Variáveis: 400 + 100 + 60 + 140 = 700
    assert summary.total_variable_expenses == D("700.00")

    # Total saídas
    assert summary.total_expenses == D("2050.00")

    # Disponível: 3800.50 - 1350 - 700 = 1750.50
    assert summary.available_balance == D("1750.50")


def test_category_breakdown(db: Session):
    period = _seed_month(db, 2026, 8)
    summary = svc.build_period_summary(db, period)
    bd = summary.variable_expenses_by_category
    names = {x["name"]: float(x["amount"]) for x in bd}
    assert names["Alimentação"] == 500.0
    assert names["Lazer"] == 60.0
    assert names["Transporte"] == 140.0

    total_pct = sum(x["percentage"] for x in bd)
    # 100% +/- arredondamento
    assert abs(total_pct - 100.0) < 0.05


def test_history_preserved_when_changing_month(db: Session):
    p_aug = _seed_month(db, 2026, 8)
    sum_aug = svc.build_period_summary(db, p_aug)

    # Ao abrir setembro, nada de agosto muda
    p_sep = svc.get_or_create_period_by_ym(db, 2026, 9)
    sum_sep = svc.build_period_summary(db, p_sep)

    sum_aug_again = svc.build_period_summary(db, p_aug)

    assert sum_aug.total_incomes == sum_aug_again.total_incomes
    assert sum_aug_again.total_incomes == D("3800.50")

    # setembro começa zerado (exceto fixas recorrentes)
    # Fixas recorrentes foram criadas para setembro
    assert sum_sep.total_incomes == D("0.00")
    assert sum_sep.total_variable_expenses == D("0.00")
    # Fixas devem ter sido geradas: Aluguel, Internet, Mensalidade
    assert sum_sep.total_fixed_expenses == D("1350.00")
    assert sum_sep.fixed_expenses_pending_count == 3


# ======================================================================
# Validations
# ======================================================================

def test_income_entry_date_must_belong_to_period(db: Session):
    period = svc.get_or_create_period_by_ym(db, 2026, 8)
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        svc.create_income(db, IncomeEntryCreate(
            period_id=period.id, description="Teste",
            amount=D("100.00"),
            entry_date=date(2026, 9, 1),  # data fora do período
            income_type=IncomeType.VARIAVEL,
        ))
    assert exc.value.status_code == 422


def test_income_negative_amount_rejected_by_schema(db: Session):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        IncomeEntryCreate(
            period_id=1, description="X",
            amount=D("-1.00"),
            entry_date=date(2026, 8, 1),
            income_type=IncomeType.VARIAVEL,
        )
