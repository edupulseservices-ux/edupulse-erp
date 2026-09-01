from extensions import db


class Wing(db.Model):
    __tablename__ = "wings"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)

    coordinator_id = db.Column(db.Integer, db.ForeignKey("users.id"))

    classes = db.relationship("Class", back_populates="wing", cascade="all, delete-orphan")
    teachers = db.relationship("Teacher", back_populates="wing")
    subjects = db.relationship("Subject", back_populates="wing", cascade="all, delete-orphan")

    coordinator = db.relationship("User", foreign_keys=[coordinator_id])
