from extensions import db


class MeetingRequest(db.Model):
    __tablename__ = "meeting_requests"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    requested_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending", nullable=False)
    approved_time = db.Column(db.Time)
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    updated_at = db.Column(db.DateTime, onupdate=db.func.now())

    student = db.relationship("Student")
    teacher = db.relationship("User", foreign_keys=[teacher_id])
    approver = db.relationship("User", foreign_keys=[approved_by])
