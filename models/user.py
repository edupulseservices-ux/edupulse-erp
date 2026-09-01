from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

ROLE_ADMIN = "admin"
ROLE_PRINCIPAL = "principal"
ROLE_COORDINATOR = "coordinator"
ROLE_TEACHER = "teacher"
ROLE_STUDENT = "student"
ROLE_LIBRARIAN = "librarian"

ROLE_CHOICES = (
    ROLE_ADMIN,
    ROLE_PRINCIPAL,
    ROLE_COORDINATOR,
    ROLE_TEACHER,
    ROLE_STUDENT,
    ROLE_LIBRARIAN,
)

class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    teacher_profile = db.relationship(
        "Teacher",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    student_profile = db.relationship(
        "Student",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles):
        return self.role in roles
