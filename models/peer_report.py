from extensions import db


class PeerReport(db.Model):
    __tablename__ = "peer_reports"

    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    target_type = db.Column(db.String(20), nullable=False)  # post | reply
    target_id = db.Column(db.Integer, nullable=False, index=True)
    reason = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    status = db.Column(db.String(20), default="open", nullable=False)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("users.id"))
    created_at = db.Column(db.DateTime, server_default=db.func.now())
    reviewed_at = db.Column(db.DateTime)

    reporter = db.relationship("Student")
    reviewer = db.relationship("User")
