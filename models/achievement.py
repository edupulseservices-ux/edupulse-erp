from extensions import db


class Achievement(db.Model):
    __tablename__ = "achievements"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)

    title = db.Column(db.String(150), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    level = db.Column(db.String(50), nullable=False, index=True)
    event_name = db.Column(db.String(150))
    organizer = db.Column(db.String(150))
    event_date = db.Column(db.Date, nullable=False, index=True)
    position = db.Column(db.String(50))
    score = db.Column(db.String(50))
    proof_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, server_default=db.func.now(), index=True)

    student = db.relationship("Student")
    achievement_class = db.relationship("Class")
    creator = db.relationship("User")
