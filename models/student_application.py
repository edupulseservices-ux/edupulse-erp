from extensions import db


class StudentApplication(db.Model):
    __tablename__ = "student_applications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    desired_class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), index=True)
    full_name = db.Column(db.String(150), nullable=False)
    gender = db.Column(db.String(20))
    dob = db.Column(db.Date)
    guardian_name = db.Column(db.String(150))
    guardian_phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    photo_path = db.Column(db.String(255))
    status = db.Column(db.String(30), default="pending", nullable=False, index=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    user = db.relationship("User")
    desired_class = db.relationship("Class")
