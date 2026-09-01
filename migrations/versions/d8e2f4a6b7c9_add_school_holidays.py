"""add school holidays

Revision ID: d8e2f4a6b7c9
Revises: c7a1f2d9e4b1
"""
from alembic import op
import sqlalchemy as sa
revision = "d8e2f4a6b7c9"
down_revision = "c7a1f2d9e4b1"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("school_holidays",
        sa.Column("id",sa.Integer(),nullable=False),
        sa.Column("date",sa.Date(),nullable=False),
        sa.Column("title",sa.String(length=120),nullable=False,server_default="School holiday"),
        sa.Column("marked_by",sa.Integer(),nullable=False),
        sa.Column("created_at",sa.DateTime(),nullable=False,server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["marked_by"],["users.id"]),
        sa.PrimaryKeyConstraint("id"),sa.UniqueConstraint("date"))
    op.create_index("ix_school_holidays_date","school_holidays",["date"],unique=True)
def downgrade():
    op.drop_index("ix_school_holidays_date",table_name="school_holidays")
    op.drop_table("school_holidays")
