from extensions import db


class CafeteriaTransaction(db.Model):
    __tablename__ = "cafeteria_transactions"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    transaction_date = db.Column(
        db.Date,
        nullable=False,
        index=True,
        server_default=db.func.current_date(),
    )
    transaction_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now(), index=True)
    source = db.Column(db.String(30), nullable=False, default="manual", server_default="manual", index=True)
    reference = db.Column(db.String(100))
    notes = db.Column(db.String(255))
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())

    student = db.relationship("Student", back_populates="cafeteria_transactions")
    creator = db.relationship("User")
