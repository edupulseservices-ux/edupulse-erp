from extensions import db


class Attendance(db.Model):
    __tablename__ = "attendance"
    __table_args__ = (
        db.UniqueConstraint("class_id", "date", name="uq_attendance_class_date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    entries = db.relationship(
        "AttendanceEntry", back_populates="attendance", cascade="all, delete-orphan"
    )
    attendance_class = db.relationship("Class")
    creator = db.relationship("User")


class AttendanceEntry(db.Model):
    __tablename__ = "attendance_entries"
    __table_args__ = (
        db.UniqueConstraint("attendance_id", "student_id", name="uq_attendance_entry"),
    )

    id = db.Column(db.Integer, primary_key=True)
    attendance_id = db.Column(db.Integer, db.ForeignKey("attendance.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="present")
    remark = db.Column(db.String(255))

    attendance = db.relationship("Attendance", back_populates="entries")
    student = db.relationship("Student")
