"""vidyasetu gamification and challenges

Revision ID: e1a2b3c4d5e6
Revises: b7f874ca5220
Create Date: 2026-03-16 20:40:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "e1a2b3c4d5e6"
down_revision = "b7f874ca5220"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "peer_helpful_awards",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("reply_id", sa.Integer(), nullable=False),
        sa.Column("awarded_by_student_id", sa.Integer(), nullable=False),
        sa.Column("awarded_to_student_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["awarded_by_student_id"], ["students.id"]),
        sa.ForeignKeyConstraint(["awarded_to_student_id"], ["students.id"]),
        sa.ForeignKeyConstraint(["post_id"], ["peer_posts.id"]),
        sa.ForeignKeyConstraint(["reply_id"], ["peer_replies.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("awarded_by_student_id", "reply_id", name="uq_helpful_award_owner_reply"),
    )
    op.create_index(op.f("ix_peer_helpful_awards_post_id"), "peer_helpful_awards", ["post_id"], unique=False)
    op.create_index(op.f("ix_peer_helpful_awards_reply_id"), "peer_helpful_awards", ["reply_id"], unique=False)
    op.create_index(
        op.f("ix_peer_helpful_awards_awarded_by_student_id"),
        "peer_helpful_awards",
        ["awarded_by_student_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_peer_helpful_awards_awarded_to_student_id"),
        "peer_helpful_awards",
        ["awarded_to_student_id"],
        unique=False,
    )
    op.create_index(op.f("ix_peer_helpful_awards_created_at"), "peer_helpful_awards", ["created_at"], unique=False)

    op.create_table(
        "topic_challenges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("class_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("week_end", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"]),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_topic_challenges_class_id"), "topic_challenges", ["class_id"], unique=False)
    op.create_index(op.f("ix_topic_challenges_created_by"), "topic_challenges", ["created_by"], unique=False)
    op.create_index(op.f("ix_topic_challenges_status"), "topic_challenges", ["status"], unique=False)
    op.create_index(op.f("ix_topic_challenges_week_end"), "topic_challenges", ["week_end"], unique=False)
    op.create_index(op.f("ix_topic_challenges_week_start"), "topic_challenges", ["week_start"], unique=False)

    op.create_table(
        "topic_challenge_submissions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("challenge_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["challenge_id"], ["topic_challenges.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("challenge_id", "student_id", name="uq_challenge_submission_per_student"),
    )
    op.create_index(
        op.f("ix_topic_challenge_submissions_challenge_id"),
        "topic_challenge_submissions",
        ["challenge_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_topic_challenge_submissions_student_id"),
        "topic_challenge_submissions",
        ["student_id"],
        unique=False,
    )


def downgrade():
    op.drop_index(op.f("ix_topic_challenge_submissions_student_id"), table_name="topic_challenge_submissions")
    op.drop_index(op.f("ix_topic_challenge_submissions_challenge_id"), table_name="topic_challenge_submissions")
    op.drop_table("topic_challenge_submissions")

    op.drop_index(op.f("ix_topic_challenges_week_start"), table_name="topic_challenges")
    op.drop_index(op.f("ix_topic_challenges_week_end"), table_name="topic_challenges")
    op.drop_index(op.f("ix_topic_challenges_status"), table_name="topic_challenges")
    op.drop_index(op.f("ix_topic_challenges_created_by"), table_name="topic_challenges")
    op.drop_index(op.f("ix_topic_challenges_class_id"), table_name="topic_challenges")
    op.drop_table("topic_challenges")

    op.drop_index(op.f("ix_peer_helpful_awards_created_at"), table_name="peer_helpful_awards")
    op.drop_index(op.f("ix_peer_helpful_awards_awarded_to_student_id"), table_name="peer_helpful_awards")
    op.drop_index(op.f("ix_peer_helpful_awards_awarded_by_student_id"), table_name="peer_helpful_awards")
    op.drop_index(op.f("ix_peer_helpful_awards_reply_id"), table_name="peer_helpful_awards")
    op.drop_index(op.f("ix_peer_helpful_awards_post_id"), table_name="peer_helpful_awards")
    op.drop_table("peer_helpful_awards")
