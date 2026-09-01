from extensions import db


class LibraryBook(db.Model):
    __tablename__ = "library_books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False, index=True)
    author = db.Column(db.String(150), nullable=False, index=True)
    isbn = db.Column(db.String(30), unique=True, index=True)
    subject = db.Column(db.String(100), index=True)
    shelf_code = db.Column(db.String(50))
    total_copies = db.Column(db.Integer, nullable=False, default=1)
    available_copies = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)

    issues = db.relationship(
        "LibraryIssue",
        back_populates="book",
        cascade="all, delete-orphan",
    )

