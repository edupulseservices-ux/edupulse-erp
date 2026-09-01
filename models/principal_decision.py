from extensions import db

class PrincipalDecision(db.Model):
    __tablename__ = "principal_decisions"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    metric = db.Column(db.String(40), nullable=False)
    baseline_value = db.Column(db.Float, nullable=False, default=0)
    target_value = db.Column(db.Float)
    notes = db.Column(db.Text)
    started_on = db.Column(db.Date, nullable=False, server_default=db.func.current_date())
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.now())
    creator = db.relationship("User")
