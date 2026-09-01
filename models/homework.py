from extensions import db


class Homework(db.Model):
    __tablename__ = "homework"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    due_date = db.Column(db.Date)
    attachment_path = db.Column(db.String(255))
    attachment_name = db.Column(db.String(255))
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    homework_class = db.relationship("Class")
    subject = db.relationship("Subject")
    creator = db.relationship("User")
    submissions = db.relationship(
        "HomeworkSubmission",
        back_populates="homework",
        cascade="all, delete-orphan",
    )
