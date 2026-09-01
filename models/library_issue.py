from extensions import db


class LibraryIssue(db.Model):
    __tablename__ = "library_issues"
    __table_args__ = (
        db.CheckConstraint(
            "(student_id IS NOT NULL AND teacher_id IS NULL) OR (student_id IS NULL AND teacher_id IS NOT NULL)",
            name="ck_library_issue_single_borrower",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey("library_books.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=True, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("teachers.id"), nullable=True, index=True)
    issued_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    issued_on = db.Column(db.Date, nullable=False, default=db.func.current_date())
    due_on = db.Column(db.Date, nullable=False, index=True)
    returned_on = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="issued", index=True)
    fine_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)

    book = db.relationship("LibraryBook", back_populates="issues")
    student = db.relationship("Student")
    teacher = db.relationship("Teacher")
    issuer = db.relationship("User")

