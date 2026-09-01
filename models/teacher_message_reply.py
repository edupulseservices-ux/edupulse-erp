from extensions import db


class TeacherMessageReply(db.Model):
    __tablename__ = "teacher_message_replies"

    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey("teacher_messages.id"), nullable=False, index=True)
    sender_role = db.Column(db.String(20), nullable=False)  # teacher | student
    sender_id = db.Column(db.Integer, nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    message = db.relationship("TeacherMessage", back_populates="replies")
