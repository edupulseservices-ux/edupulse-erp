from extensions import db


class TeacherMessage(db.Model):
    __tablename__ = "teacher_messages"

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    target_type = db.Column(db.String(20), nullable=False)  # class | student
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), index=True)
    subject = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    teacher = db.relationship("User")
    target_class = db.relationship("Class")
    target_student = db.relationship("Student")
    replies = db.relationship(
        "TeacherMessageReply",
        back_populates="message",
        cascade="all, delete-orphan",
    )
