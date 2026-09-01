from extensions import db


class StudentStateSignal(db.Model):
    __tablename__ = "student_state_signals"
    __table_args__ = (
        db.UniqueConstraint("student_id", "signal_date", name="uq_student_state_signal_day"),
        db.CheckConstraint(
            "state IN ('good', 'okay', 'struggling')",
            name="ck_student_state_signal_state",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(
        db.Integer,
        db.ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    signal_date = db.Column(db.Date, nullable=False, index=True)
    state = db.Column(db.String(20), nullable=False, index=True)
    want_to_talk = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now(),
        onupdate=db.func.now(),
    )

    student = db.relationship("Student", back_populates="state_signals")

