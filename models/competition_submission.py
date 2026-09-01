from extensions import db


class CompetitionSubmission(db.Model):
    __tablename__ = "competition_submissions"

    id = db.Column(db.Integer, primary_key=True)
    competition_id = db.Column(db.Integer, db.ForeignKey("competitions.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    text_entry = db.Column(db.Text)
    file_path = db.Column(db.String(255))
    link = db.Column(db.String(255))
    status = db.Column(db.String(20), default="submitted", nullable=False)
    submitted_at = db.Column(db.DateTime, server_default=db.func.now())

    competition = db.relationship("Competition", back_populates="submissions")
    student = db.relationship("Student")

    __table_args__ = (
        db.UniqueConstraint("competition_id", "student_id", name="uq_competition_student"),
    )
