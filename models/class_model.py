from extensions import db


class Class(db.Model):
    __tablename__ = "classes"
    __table_args__ = (
        db.UniqueConstraint("name", "section", "wing_id", "academic_year_id", name="uq_class"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(10), nullable=False)
    grade_level = db.Column(db.Integer)

    wing_id = db.Column(db.Integer, db.ForeignKey("wings.id"), nullable=False, index=True)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"), nullable=False, index=True)

    wing = db.relationship("Wing", back_populates="classes")
    academic_year = db.relationship("AcademicYear", back_populates="classes")
    students = db.relationship("Student", back_populates="student_class", cascade="all, delete-orphan")
    teacher_assignments = db.relationship(
        "TeacherAssignment", back_populates="assigned_class", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Class {self.name}-{self.section}>"
