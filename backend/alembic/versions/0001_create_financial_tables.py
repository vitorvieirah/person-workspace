"""create_financial_tables

Cria a estrutura inicial do módulo financeiro e popula categorias padrão.
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "0001_create_financial_tables"
down_revision = None
branch_labels = None
depends_on = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


DEFAULT_CATEGORIES = [
    ("Alimenta\u00e7\u00e3o", "#ef4444"),
    ("Transporte", "#3b82f6"),
    ("Lazer", "#8b5cf6"),
    ("Sa\u00fade", "#10b981"),
    ("Combust\u00edvel", "#f97316"),
    ("Compras", "#f59e0b"),
    ("Educa\u00e7\u00e3o", "#0ea5e9"),
    ("Outros", "#6b7280"),
]


def upgrade() -> None:
    op.create_table(
        "month_periods",
        sa.Column("id", mysql.BIGINT(unsigned=False), autoincrement=True, nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("`month` BETWEEN 1 AND 12", name="ck_month_periods_month_valid"),
        sa.UniqueConstraint("year", "month", name="uq_month_periods_year_month"),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_month_periods_year_month", "month_periods", ["year", "month"], unique=False
    )

    op.create_table(
        "expense_categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("color", sa.String(length=7), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_expense_categories_name"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "recurring_expenses",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("description", sa.String(length=200), nullable=False),
        sa.Column("default_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("started_at", sa.Date(), nullable=False),
        sa.Column("ended_at", sa.Date(), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("`default_amount` >= 0", name="ck_recurring_expenses_amount_non_negative"),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )

    op.create_table(
        "income_entries",
        sa.Column("id", mysql.BIGINT(unsigned=False), autoincrement=True, nullable=False),
        sa.Column("period_id", mysql.BIGINT(unsigned=False), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column(
            "income_type",
            sa.Enum("FIXA", "VARIAVEL", name="incometype"),
            nullable=False,
        ),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("`amount` >= 0", name="ck_income_entries_amount_non_negative"),
        sa.ForeignKeyConstraint(
            ["period_id"],
            ["month_periods.id"],
            name="fk_income_entries_period",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_income_entries_period_id", "income_entries", ["period_id"], unique=False
    )

    op.create_table(
        "fixed_expense_instances",
        sa.Column("id", mysql.BIGINT(unsigned=False), autoincrement=True, nullable=False),
        sa.Column("period_id", mysql.BIGINT(unsigned=False), nullable=False),
        sa.Column("recurring_expense_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column(
            "payment_status",
            sa.Enum("PAGO", "PENDENTE", name="paymentstatus"),
            nullable=False,
            server_default="PENDENTE",
        ),
        sa.Column("paid_at", sa.Date(), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "`amount` >= 0", name="ck_fixed_expense_instances_amount_non_negative"
        ),
        sa.UniqueConstraint(
            "period_id",
            "recurring_expense_id",
            name="uq_fixed_expense_instances_period_recurring",
        ),
        sa.ForeignKeyConstraint(
            ["period_id"],
            ["month_periods.id"],
            name="fk_fixed_expense_instances_period",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["recurring_expense_id"],
            ["recurring_expenses.id"],
            name="fk_fixed_expense_instances_recurring",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_fixed_expense_instances_period_id",
        "fixed_expense_instances",
        ["period_id"],
        unique=False,
    )
    op.create_index(
        "ix_fixed_expense_instances_recurring_id",
        "fixed_expense_instances",
        ["recurring_expense_id"],
        unique=False,
    )

    op.create_table(
        "variable_expenses",
        sa.Column("id", mysql.BIGINT(unsigned=False), autoincrement=True, nullable=False),
        sa.Column("period_id", mysql.BIGINT(unsigned=False), nullable=False),
        sa.Column("description", sa.String(length=200), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("`amount` >= 0", name="ck_variable_expenses_amount_non_negative"),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["expense_categories.id"],
            name="fk_variable_expenses_category",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["period_id"],
            ["month_periods.id"],
            name="fk_variable_expenses_period",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_variable_expenses_period_id", "variable_expenses", ["period_id"], unique=False
    )
    op.create_index(
        "ix_variable_expenses_category_id", "variable_expenses", ["category_id"], unique=False
    )

    categories_table = sa.table(
        "expense_categories",
        sa.column("name", sa.String),
        sa.column("color", sa.String),
        sa.column("is_active", sa.Boolean),
        sa.column("created_at", sa.DateTime),
    )
    created = _utcnow()
    op.bulk_insert(
        categories_table,
        [
            {
                "name": name,
                "color": color,
                "is_active": True,
                "created_at": created,
            }
            for name, color in DEFAULT_CATEGORIES
        ],
    )


def downgrade() -> None:
    op.drop_index("ix_variable_expenses_category_id", table_name="variable_expenses")
    op.drop_index("ix_variable_expenses_period_id", table_name="variable_expenses")
    op.drop_table("variable_expenses")
    op.drop_index("ix_fixed_expense_instances_recurring_id", table_name="fixed_expense_instances")
    op.drop_index("ix_fixed_expense_instances_period_id", table_name="fixed_expense_instances")
    op.drop_table("fixed_expense_instances")
    op.drop_index("ix_income_entries_period_id", table_name="income_entries")
    op.drop_table("income_entries")
    op.drop_table("recurring_expenses")
    op.drop_table("expense_categories")
    op.drop_index("ix_month_periods_year_month", table_name="month_periods")
    op.drop_table("month_periods")

    op.execute("DROP TYPE IF EXISTS incometype")
    op.execute("DROP TYPE IF EXISTS paymentstatus")
