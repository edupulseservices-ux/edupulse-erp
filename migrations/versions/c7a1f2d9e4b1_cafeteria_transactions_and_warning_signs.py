"""cafeteria transactions and warning signs

Revision ID: c7a1f2d9e4b1
Revises: b9f2e3d4c5a6
Create Date: 2026-05-31 18:40:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "c7a1f2d9e4b1"
down_revision = "b9f2e3d4c5a6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "cafeteria_transactions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("transaction_date", sa.Date(), nullable=False, server_default=sa.text("CURRENT_DATE")),
        sa.Column("transaction_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("source", sa.String(length=30), nullable=False, server_default="manual"),
        sa.Column("reference", sa.String(length=100), nullable=True),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_cafeteria_transactions_student_id"), "cafeteria_transactions", ["student_id"], unique=False)
    op.create_index(op.f("ix_cafeteria_transactions_transaction_date"), "cafeteria_transactions", ["transaction_date"], unique=False)
    op.create_index(op.f("ix_cafeteria_transactions_transaction_at"), "cafeteria_transactions", ["transaction_at"], unique=False)
    op.create_index(op.f("ix_cafeteria_transactions_source"), "cafeteria_transactions", ["source"], unique=False)
    op.create_index(op.f("ix_cafeteria_transactions_created_by"), "cafeteria_transactions", ["created_by"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_cafeteria_transactions_created_by"), table_name="cafeteria_transactions")
    op.drop_index(op.f("ix_cafeteria_transactions_source"), table_name="cafeteria_transactions")
    op.drop_index(op.f("ix_cafeteria_transactions_transaction_at"), table_name="cafeteria_transactions")
    op.drop_index(op.f("ix_cafeteria_transactions_transaction_date"), table_name="cafeteria_transactions")
    op.drop_index(op.f("ix_cafeteria_transactions_student_id"), table_name="cafeteria_transactions")
    op.drop_table("cafeteria_transactions")
