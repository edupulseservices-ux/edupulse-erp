from extensions import db


class Competition(db.Model):
    __tablename__ = "competitions"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    rules = db.Column(db.Text)
    eligibility_min = db.Column(db.Integer)
    eligibility_max = db.Column(db.Integer)
    submission_type = db.Column(db.String(20), nullable=False)  # file/text/link/none
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default="open", nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    announced_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    announced_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    creator = db.relationship("User", foreign_keys=[created_by])
    announcer = db.relationship("User", foreign_keys=[announced_by])
    submissions = db.relationship(
        "CompetitionSubmission",
        back_populates="competition",
        cascade="all, delete-orphan",
    )
