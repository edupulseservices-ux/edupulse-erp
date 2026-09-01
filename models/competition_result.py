from extensions import db


class CompetitionResult(db.Model):
    __tablename__ = "competition_results"

    id = db.Column(db.Integer, primary_key=True)
    competition_id = db.Column(db.Integer, db.ForeignKey("competitions.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    position = db.Column(db.String(20), nullable=False)
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    competition = db.relationship("Competition")
    student = db.relationship("Student")
