"""create_productivity_tables

Cria a estrutura inicial do módulo de produtividade.
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_create_productivity_tables"
down_revision = "0001_create_financial_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "daily_productivity_targets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("target_date", sa.Date(), nullable=False),
        sa.Column("target_points", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("target_points >= 0", name="ck_daily_productivity_targets_non_negative"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("target_date", name="uq_daily_productivity_targets_date"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_daily_productivity_targets_date",
        "daily_productivity_targets",
        ["target_date"],
        unique=False,
    )

    op.create_table(
        "productivity_tasks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("classification", sa.String(length=20), nullable=False),
        sa.Column("level", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column("planned_date", sa.Date(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "classification IN ('Redução', 'Insuplemental', 'Importante')",
            name="ck_productivity_tasks_classification_valid",
        ),
        sa.CheckConstraint(
            "level IN ('Baixo', 'Médio', 'Alto')",
            name="ck_productivity_tasks_level_valid",
        ),
        sa.CheckConstraint(
            "status IN ('Pendente', 'Concluída')",
            name="ck_productivity_tasks_status_valid",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index(
        "ix_productivity_tasks_planned_date",
        "productivity_tasks",
        ["planned_date"],
        unique=False,
    )
    op.create_index(
        "ix_productivity_tasks_status",
        "productivity_tasks",
        ["status"],
        unique=False,
    )
    op.create_index(
        "ix_productivity_tasks_planned_status",
        "productivity_tasks",
        ["planned_date", "status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_productivity_tasks_planned_status", table_name="productivity_tasks")
    op.drop_index("ix_productivity_tasks_status", table_name="productivity_tasks")
    op.drop_index("ix_productivity_tasks_planned_date", table_name="productivity_tasks")
    op.drop_table("productivity_tasks")
    op.drop_index("ix_daily_productivity_targets_date", table_name="daily_productivity_targets")
    op.drop_table("daily_productivity_targets")
