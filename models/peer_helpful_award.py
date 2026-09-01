from extensions import db


class PeerHelpfulAward(db.Model):
    __tablename__ = "peer_helpful_awards"
    __table_args__ = (
        db.UniqueConstraint("awarded_by_student_id", "reply_id", name="uq_helpful_award_owner_reply"),
    )

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("peer_posts.id"), nullable=False, index=True)
    reply_id = db.Column(db.Integer, db.ForeignKey("peer_replies.id"), nullable=False, index=True)
    awarded_by_student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    awarded_to_student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False, index=True)

    post = db.relationship("PeerPost")
    reply = db.relationship("PeerReply")
    awarded_by = db.relationship("Student", foreign_keys=[awarded_by_student_id])
    awarded_to = db.relationship("Student", foreign_keys=[awarded_to_student_id])
