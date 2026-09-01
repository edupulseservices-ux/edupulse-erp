from extensions import db

class SchoolHoliday(db.Model):
    __tablename__ = "school_holidays"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, unique=True, nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False, default="School holiday")
    marked_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)
    marker = db.relationship("User")
