from extensions import db


class HomeworkSubmission(db.Model):
    __tablename__ = "homework_submissions"

    id = db.Column(db.Integer, primary_key=True)
    homework_id = db.Column(db.Integer, db.ForeignKey("homework.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    text_answer = db.Column(db.Text)
    file_path = db.Column(db.String(255))
    file_name = db.Column(db.String(255))
    submitted_at = db.Column(db.DateTime, server_default=db.func.now())
    is_late = db.Column(db.Boolean, default=False, nullable=False)
    status = db.Column(db.String(30), default="submitted", nullable=False)
    grade = db.Column(db.String(30))
    remarks = db.Column(db.Text)
    graded_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    graded_at = db.Column(db.DateTime)

    homework = db.relationship("Homework", back_populates="submissions")
    student = db.relationship("Student")
    grader = db.relationship("User")

    __table_args__ = (
        db.UniqueConstraint("homework_id", "student_id", name="uq_homework_student"),
    )
