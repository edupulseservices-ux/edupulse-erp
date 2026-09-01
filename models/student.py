from extensions import db


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    admission_no = db.Column(db.String(50), unique=True, nullable=False)
    roll_no = db.Column(db.String(20))
    full_name = db.Column(db.String(150), nullable=False, index=True)
    gender = db.Column(db.String(20))
    dob = db.Column(db.Date)
    guardian_name = db.Column(db.String(150))
    guardian_phone = db.Column(db.String(30))
    address = db.Column(db.Text)
    photo_path = db.Column(db.String(255))
    status = db.Column(db.String(30), default="active", nullable=False, index=True)
    is_alumni = db.Column(db.Boolean, default=False, nullable=False)
    canteen_points = db.Column(db.Integer, default=0, nullable=False)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False, index=True)

    user = db.relationship("User", back_populates="student_profile")
    student_class = db.relationship("Class", back_populates="students")
    academic_year = db.relationship("AcademicYear", back_populates="students")
    state_signals = db.relationship(
        "StudentStateSignal",
        back_populates="student",
        cascade="all, delete-orphan",
    )
    cafeteria_transactions = db.relationship(
        "CafeteriaTransaction",
        back_populates="student",
        cascade="all, delete-orphan",
    )

    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def __repr__(self):
        return f"<Student {self.admission_no} - {self.full_name}>"
