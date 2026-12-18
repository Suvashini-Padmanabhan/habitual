"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-17
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "habits",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("name", sa.String(40), nullable=False),
        sa.Column("icon", sa.String(16), nullable=False),
        sa.Column(
            "type",
            sa.Enum("check", "count", "duration", "avoid", name="habit_type", native_enum=False,
                    length=16, create_constraint=True),
            nullable=False,
        ),
        sa.Column("target", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(14), nullable=False),
        sa.Column("days", sa.JSON(), nullable=False),
        sa.Column("why", sa.String(140), nullable=False),
        sa.Column("reminder", sa.String(5), nullable=False),
        sa.Column("baseline", sa.Float(), nullable=False),
        sa.Column("cost", sa.Float(), nullable=False),
        sa.Column("created_on", sa.Date(), nullable=False),
        sa.Column("created_ts", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_habits"),
    )  # fmt: skip
    op.create_table(
        "habit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("habit_id", sa.String(36), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], name="fk_habit_logs_habit_id_habits", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_habit_logs"),
        sa.UniqueConstraint("habit_id", "date", name="uq_habit_logs_habit_id"),
    )  # fmt: skip
    op.create_table(
        "moods",
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("value", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint("value BETWEEN 1 AND 5", name="ck_moods_range"),
        sa.PrimaryKeyConstraint("date", name="pk_moods"),
    )
    op.create_table(
        "slips",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("habit_id", sa.String(36), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("trigger", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], name="fk_slips_habit_id_habits", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_slips"),
    )  # fmt: skip
    op.create_index("ix_slips_habit_id_date", "slips", ["habit_id", "date"])
    op.create_table(
        "urges",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("habit_id", sa.String(36), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], name="fk_urges_habit_id_habits", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_urges"),
    )  # fmt: skip
    op.create_index("ix_urges_habit_id", "urges", ["habit_id"])
    op.create_table(
        "timer_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("habit_id", sa.String(36), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("limit_min", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], name="fk_timer_sessions_habit_id_habits", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_timer_sessions"),
    )  # fmt: skip
    op.create_index("ix_timer_sessions_habit_id", "timer_sessions", ["habit_id"])


def downgrade() -> None:
    for table in ("timer_sessions", "urges", "slips", "moods", "habit_logs", "habits"):
        op.drop_table(table)
