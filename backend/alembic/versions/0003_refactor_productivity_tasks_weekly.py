"""refactor_productivity_tasks_weekly

Refatora tarefas de produtividade para recorrência semanal e nova pontuação.
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_productivity_weekly_tasks"
down_revision = "0002_create_productivity_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    table_names = set(inspector.get_table_names())

    if "productivity_tasks_legacy" not in table_names and "productivity_tasks" in table_names:
        op.rename_table("productivity_tasks", "productivity_tasks_legacy")
        table_names = set(sa.inspect(bind).get_table_names())

    if "productivity_tasks" not in table_names:
        op.create_table(
            "productivity_tasks",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("classification", sa.String(length=20), nullable=False),
            sa.Column("weekday", sa.String(length=10), nullable=False),
            sa.Column("mental_effort", sa.String(length=10), nullable=False),
            sa.Column("time_requirement", sa.String(length=10), nullable=False),
            sa.Column("impact", sa.String(length=10), nullable=False),
            sa.Column("start_date", sa.Date(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("notes", sa.String(length=500), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.CheckConstraint(
                "classification IN ('Redução', 'Insuplemental', 'Importante')",
                name="ck_productivity_tasks_weekly_classification_valid",
            ),
            sa.CheckConstraint(
                "weekday IN ('Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo')",
                name="ck_productivity_tasks_weekly_weekday_valid",
            ),
            sa.CheckConstraint(
                "mental_effort IN ('Baixo', 'Médio', 'Alto')",
                name="ck_productivity_tasks_weekly_mental_effort_valid",
            ),
            sa.CheckConstraint(
                "time_requirement IN ('Baixo', 'Médio', 'Alto')",
                name="ck_productivity_tasks_weekly_time_requirement_valid",
            ),
            sa.CheckConstraint(
                "impact IN ('Baixo', 'Médio', 'Alto')",
                name="ck_productivity_tasks_weekly_impact_valid",
            ),
            sa.PrimaryKeyConstraint("id"),
            mysql_charset="utf8mb4",
            mysql_collate="utf8mb4_unicode_ci",
        )
        op.create_index("ix_productivity_tasks_weekday", "productivity_tasks", ["weekday"], unique=False)
        op.create_index("ix_productivity_tasks_active", "productivity_tasks", ["is_active"], unique=False)
        op.create_index("ix_productivity_tasks_start_date", "productivity_tasks", ["start_date"], unique=False)

    if "productivity_task_occurrences" not in table_names:
        op.create_table(
            "productivity_task_occurrences",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("task_id", sa.Integer(), nullable=False),
            sa.Column("occurrence_date", sa.Date(), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("classification", sa.String(length=20), nullable=False),
            sa.Column("mental_effort", sa.String(length=10), nullable=False),
            sa.Column("time_requirement", sa.String(length=10), nullable=False),
            sa.Column("impact", sa.String(length=10), nullable=False),
            sa.Column("status", sa.String(length=12), nullable=False),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("notes", sa.String(length=500), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.CheckConstraint(
                "classification IN ('Redução', 'Insuplemental', 'Importante')",
                name="ck_productivity_occurrences_weekly_classification_valid",
            ),
            sa.CheckConstraint(
                "mental_effort IN ('Baixo', 'Médio', 'Alto')",
                name="ck_productivity_occurrences_weekly_mental_effort_valid",
            ),
            sa.CheckConstraint(
                "time_requirement IN ('Baixo', 'Médio', 'Alto')",
                name="ck_productivity_occurrences_weekly_time_requirement_valid",
            ),
            sa.CheckConstraint(
                "impact IN ('Baixo', 'Médio', 'Alto')",
                name="ck_productivity_occurrences_weekly_impact_valid",
            ),
            sa.CheckConstraint(
                "status IN ('Pendente', 'Concluída')",
                name="ck_productivity_occurrences_weekly_status_valid",
            ),
            sa.ForeignKeyConstraint(["task_id"], ["productivity_tasks.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("task_id", "occurrence_date", name="uq_productivity_occurrence_task_date"),
            mysql_charset="utf8mb4",
            mysql_collate="utf8mb4_unicode_ci",
        )
        op.create_index(
            "ix_productivity_occurrences_date",
            "productivity_task_occurrences",
            ["occurrence_date"],
            unique=False,
        )
        op.create_index(
            "ix_productivity_occurrences_status",
            "productivity_task_occurrences",
            ["status"],
            unique=False,
        )
        op.create_index(
            "ix_productivity_occurrences_date_status",
            "productivity_task_occurrences",
            ["occurrence_date", "status"],
            unique=False,
        )


def downgrade() -> None:
    op.drop_index("ix_productivity_occurrences_date_status", table_name="productivity_task_occurrences")
    op.drop_index("ix_productivity_occurrences_status", table_name="productivity_task_occurrences")
    op.drop_index("ix_productivity_occurrences_date", table_name="productivity_task_occurrences")
    op.drop_table("productivity_task_occurrences")

    op.drop_index("ix_productivity_tasks_start_date", table_name="productivity_tasks")
    op.drop_index("ix_productivity_tasks_active", table_name="productivity_tasks")
    op.drop_index("ix_productivity_tasks_weekday", table_name="productivity_tasks")
    op.drop_table("productivity_tasks")

    op.rename_table("productivity_tasks_legacy", "productivity_tasks")
