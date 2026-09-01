from extensions import db


class TeacherAssignment(db.Model):
    __tablename__ = "teacher_assignments"
    __table_args__ = (
        db.UniqueConstraint(
            "teacher_id",
            "class_id",
            "subject_id",
            "academic_year_id",
            name="uq_teacher_assignment",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id"), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False)

    teacher = db.relationship("Teacher", back_populates="assignments")
    assigned_class = db.relationship("Class", back_populates="teacher_assignments")
    subject = db.relationship("Subject", back_populates="teacher_assignments")
    academic_year = db.relationship("AcademicYear", back_populates="teacher_assignments")

    created_at = db.Column(db.DateTime, server_default=db.func.now())
