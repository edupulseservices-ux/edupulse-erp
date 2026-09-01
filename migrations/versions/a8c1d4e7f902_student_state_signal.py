"""student state signal

Revision ID: a8c1d4e7f902
Revises: e1a2b3c4d5e6
Create Date: 2026-04-03 18:40:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a8c1d4e7f902"
down_revision = "e1a2b3c4d5e6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "student_state_signals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("signal_date", sa.Date(), nullable=False),
        sa.Column("state", sa.String(length=20), nullable=False),
        sa.Column("want_to_talk", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "state IN ('good', 'okay', 'struggling')",
            name="ck_student_state_signal_state",
        ),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("student_id", "signal_date", name="uq_student_state_signal_day"),
    )
    op.create_index(
        op.f("ix_student_state_signals_student_id"),
        "student_state_signals",
        ["student_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_student_state_signals_signal_date"),
        "student_state_signals",
        ["signal_date"],
        unique=False,
    )
    op.create_index(
        op.f("ix_student_state_signals_state"),
        "student_state_signals",
        ["state"],
        unique=False,
    )


def downgrade():
    op.drop_index(op.f("ix_student_state_signals_state"), table_name="student_state_signals")
    op.drop_index(op.f("ix_student_state_signals_signal_date"), table_name="student_state_signals")
    op.drop_index(op.f("ix_student_state_signals_student_id"), table_name="student_state_signals")
    op.drop_table("student_state_signals")

