from extensions import db


class PeerPost(db.Model):
    __tablename__ = "peer_posts"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    attachment_path = db.Column(db.String(255))
    status = db.Column(db.String(20), default="active", nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    student = db.relationship("Student")
    replies = db.relationship(
        "PeerReply",
        back_populates="post",
        cascade="all, delete-orphan",
    )
