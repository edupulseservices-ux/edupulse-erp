from extensions import db


class PeerReply(db.Model):
    __tablename__ = "peer_replies"

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("peer_posts.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="active", nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    post = db.relationship("PeerPost", back_populates="replies")
    student = db.relationship("Student")
