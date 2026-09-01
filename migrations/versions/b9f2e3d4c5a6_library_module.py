"""library module

Revision ID: b9f2e3d4c5a6
Revises: a8c1d4e7f902
Create Date: 2026-04-04 22:45:00.000000

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b9f2e3d4c5a6"
down_revision = "a8c1d4e7f902"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "library_books",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("author", sa.String(length=150), nullable=False),
        sa.Column("isbn", sa.String(length=30), nullable=True),
        sa.Column("subject", sa.String(length=100), nullable=True),
        sa.Column("shelf_code", sa.String(length=50), nullable=True),
        sa.Column("total_copies", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("available_copies", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_library_books_title"), "library_books", ["title"], unique=False)
    op.create_index(op.f("ix_library_books_author"), "library_books", ["author"], unique=False)
    op.create_index(op.f("ix_library_books_isbn"), "library_books", ["isbn"], unique=True)
    op.create_index(op.f("ix_library_books_subject"), "library_books", ["subject"], unique=False)
    op.create_index(op.f("ix_library_books_status"), "library_books", ["status"], unique=False)

    op.create_table(
        "library_issues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("book_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=True),
        sa.Column("teacher_id", sa.Integer(), nullable=True),
        sa.Column("issued_by", sa.Integer(), nullable=False),
        sa.Column("issued_on", sa.Date(), nullable=False),
        sa.Column("due_on", sa.Date(), nullable=False),
        sa.Column("returned_on", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="issued"),
        sa.Column("fine_amount", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.CheckConstraint(
            "(student_id IS NOT NULL AND teacher_id IS NULL) OR (student_id IS NULL AND teacher_id IS NOT NULL)",
            name="ck_library_issue_single_borrower",
        ),
        sa.ForeignKeyConstraint(["book_id"], ["library_books.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.ForeignKeyConstraint(["teacher_id"], ["teachers.id"]),
        sa.ForeignKeyConstraint(["issued_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_library_issues_book_id"), "library_issues", ["book_id"], unique=False)
    op.create_index(op.f("ix_library_issues_student_id"), "library_issues", ["student_id"], unique=False)
    op.create_index(op.f("ix_library_issues_teacher_id"), "library_issues", ["teacher_id"], unique=False)
    op.create_index(op.f("ix_library_issues_issued_by"), "library_issues", ["issued_by"], unique=False)
    op.create_index(op.f("ix_library_issues_due_on"), "library_issues", ["due_on"], unique=False)
    op.create_index(op.f("ix_library_issues_status"), "library_issues", ["status"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_library_issues_status"), table_name="library_issues")
    op.drop_index(op.f("ix_library_issues_due_on"), table_name="library_issues")
    op.drop_index(op.f("ix_library_issues_issued_by"), table_name="library_issues")
    op.drop_index(op.f("ix_library_issues_teacher_id"), table_name="library_issues")
    op.drop_index(op.f("ix_library_issues_student_id"), table_name="library_issues")
    op.drop_index(op.f("ix_library_issues_book_id"), table_name="library_issues")
    op.drop_table("library_issues")

    op.drop_index(op.f("ix_library_books_status"), table_name="library_books")
    op.drop_index(op.f("ix_library_books_subject"), table_name="library_books")
    op.drop_index(op.f("ix_library_books_isbn"), table_name="library_books")
    op.drop_index(op.f("ix_library_books_author"), table_name="library_books")
    op.drop_index(op.f("ix_library_books_title"), table_name="library_books")
    op.drop_table("library_books")

