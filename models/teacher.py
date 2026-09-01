from extensions import db


class Teacher(db.Model):
    __tablename__ = "teachers"

    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(50), unique=True, nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30))
    email = db.Column(db.String(150))
    photo_path = db.Column(db.String(255))

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True)
    wing_id = db.Column(db.Integer, db.ForeignKey("wings.id"), nullable=False, index=True)

    user = db.relationship("User", back_populates="teacher_profile")
    wing = db.relationship("Wing", back_populates="teachers")
    assignments = db.relationship(
        "TeacherAssignment", back_populates="teacher", cascade="all, delete-orphan"
    )

    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def __repr__(self):
        return f"<Teacher {self.employee_code} - {self.full_name}>"
