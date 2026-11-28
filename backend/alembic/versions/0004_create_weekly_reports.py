"""create_weekly_reports

Cria a tabela de fechamento semanal com campos subjetivos e snapshot final.
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_create_weekly_reports"
down_revision = "0003_productivity_weekly_tasks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "weekly_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("week_start_date", sa.Date(), nullable=False),
        sa.Column("week_end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("mood", sa.String(length=16), nullable=True),
        sa.Column("general_summary", sa.String(length=4000), nullable=True),
        sa.Column("snapshot_data", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("finalized_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint(
            "status IN ('Pendente de finalização', 'Finalizado')",
            name="ck_weekly_reports_status_valid",
        ),
        sa.CheckConstraint(
            "mood IS NULL OR mood IN ('very_bad', 'bad', 'neutral', 'good', 'great')",
            name="ck_weekly_reports_mood_valid",
        ),
        sa.CheckConstraint(
            "week_end_date >= week_start_date",
            name="ck_weekly_reports_period_order",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("week_start_date", "week_end_date", name="uq_weekly_reports_period"),
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
    )
    op.create_index("ix_weekly_reports_start_date", "weekly_reports", ["week_start_date"], unique=False)
    op.create_index("ix_weekly_reports_status", "weekly_reports", ["status"], unique=False)
    op.create_index("ix_weekly_reports_created_at", "weekly_reports", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_weekly_reports_created_at", table_name="weekly_reports")
    op.drop_index("ix_weekly_reports_status", table_name="weekly_reports")
    op.drop_index("ix_weekly_reports_start_date", table_name="weekly_reports")
    op.drop_table("weekly_reports")
