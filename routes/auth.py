from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required

from models import User, StudentApplication, Class
from school_defaults import ensure_defaults, get_current_year
from extensions import db
from models.user import (
    ROLE_ADMIN,
    ROLE_PRINCIPAL,
    ROLE_COORDINATOR,
    ROLE_TEACHER,
    ROLE_STUDENT,
    ROLE_LIBRARIAN,
)
from datetime import datetime

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password) and user.is_active:
            normalized_role = (user.role or "").strip().lower()
            if user.role != normalized_role:
                user.role = normalized_role
                db.session.commit()
            login_user(user)
            if user.role == ROLE_ADMIN:
                return redirect(url_for("admin.dashboard"))
            if user.role == ROLE_PRINCIPAL:
                return redirect(url_for("dashboards.principal_dashboard"))
            if user.role == ROLE_COORDINATOR:
                return redirect(url_for("dashboards.coordinator_dashboard"))
            if user.role == ROLE_TEACHER:
                return redirect(url_for("dashboards.teacher_dashboard"))
            if user.role == ROLE_STUDENT:
                return redirect(url_for("dashboards.student_dashboard"))
            if user.role == ROLE_LIBRARIAN:
                return redirect(url_for("librarian.dashboard"))
            return redirect(url_for("auth.login"))
        flash("Invalid credentials or inactive account.", "error")
    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    ensure_defaults()
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        gender = request.form.get("gender", "").strip()
        dob = request.form.get("dob")
        guardian_name = request.form.get("guardian_name", "").strip()
        guardian_phone = request.form.get("guardian_phone", "").strip()
        address = request.form.get("address", "").strip()
        desired_class_id = request.form.get("desired_class_id")
        photo = request.files.get("photo")
        photo_path = None
        if photo and photo.filename:
            from routes.admin import save_upload
            photo_path = save_upload(photo, "students")
        if not full_name or not email or not password:
            flash("All fields are required.", "error")
        elif User.query.filter_by(email=email).first():
            flash("Email already registered.", "error")
        else:
            user = User(full_name=full_name, email=email, role=ROLE_STUDENT, is_active=False)
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            application = StudentApplication(
                user_id=user.id,
                status="pending",
                desired_class_id=desired_class_id or None,
                full_name=full_name,
                gender=gender or None,
                dob=datetime.strptime(dob, "%Y-%m-%d").date() if dob else None,
                guardian_name=guardian_name or None,
                guardian_phone=guardian_phone or None,
                address=address or None,
                photo_path=photo_path,
            )
            db.session.add(application)
            db.session.commit()
            flash("Signup received. Await admin approval.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/signup.html")
