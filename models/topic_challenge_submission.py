from extensions import db


class TopicChallengeSubmission(db.Model):
    __tablename__ = "topic_challenge_submissions"
    __table_args__ = (
        db.UniqueConstraint("challenge_id", "student_id", name="uq_challenge_submission_per_student"),
    )

    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey("topic_challenges.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    answer = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
    updated_at = db.Column(db.DateTime, onupdate=db.func.now())

    challenge = db.relationship("TopicChallenge")
    student = db.relationship("Student")
