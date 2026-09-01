from extensions import db


class Subject(db.Model):
    __tablename__ = "subjects"
    __table_args__ = (
        db.UniqueConstraint("name", "wing_id", "academic_year_id", name="uq_subject"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(50))

    wing_id = db.Column(db.Integer, db.ForeignKey("wings.id"), nullable=False)
    academic_year_id = db.Column(db.Integer, db.ForeignKey("academic_years.id"))

    wing = db.relationship("Wing", back_populates="subjects")
    academic_year = db.relationship("AcademicYear", back_populates="subjects")
    teacher_assignments = db.relationship(
        "TeacherAssignment", back_populates="subject", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Subject {self.name}>"
