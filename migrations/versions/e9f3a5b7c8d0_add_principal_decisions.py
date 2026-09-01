"""add principal decisions

Revision ID: e9f3a5b7c8d0
Revises: d8e2f4a6b7c9
"""
from alembic import op
import sqlalchemy as sa
revision = "e9f3a5b7c8d0"
down_revision = "d8e2f4a6b7c9"
branch_labels = None
depends_on = None
def upgrade():
    op.create_table("principal_decisions",
        sa.Column("id",sa.Integer(),nullable=False),
        sa.Column("title",sa.String(length=180),nullable=False),
        sa.Column("metric",sa.String(length=40),nullable=False),
        sa.Column("baseline_value",sa.Float(),nullable=False,server_default="0"),
        sa.Column("target_value",sa.Float(),nullable=True),
        sa.Column("notes",sa.Text(),nullable=True),
        sa.Column("started_on",sa.Date(),nullable=False,server_default=sa.text("CURRENT_DATE")),
        sa.Column("created_by",sa.Integer(),nullable=False),
        sa.Column("created_at",sa.DateTime(),nullable=False,server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["created_by"],["users.id"]),sa.PrimaryKeyConstraint("id"))
def downgrade():
    op.drop_table("principal_decisions")
