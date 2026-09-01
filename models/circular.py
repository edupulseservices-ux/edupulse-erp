from extensions import db


class Circular(db.Model):
    __tablename__ = "circulars"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.Text)
    file_path = db.Column(db.String(255))
    wing_id = db.Column(db.Integer, db.ForeignKey("wings.id"), index=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    wing = db.relationship("Wing")
    creator = db.relationship("User")
