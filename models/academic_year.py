from extensions import db
from datetime import date


class AcademicYear(db.Model):
    __tablename__ = "academic_years"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), nullable=False, unique=True)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    is_current = db.Column(db.Boolean, default=False)

    classes = db.relationship("Class", back_populates="academic_year", cascade="all, delete-orphan")
    students = db.relationship("Student", back_populates="academic_year", cascade="all, delete-orphan")
    subjects = db.relationship("Subject", back_populates="academic_year", cascade="all, delete-orphan")
    teacher_assignments = db.relationship(
        "TeacherAssignment", back_populates="academic_year", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<AcademicYear {self.name}>"
