import os
from datetime import datetime, date, timedelta
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, Response, abort, jsonify
from flask_login import login_required
from flask_login import current_user
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, case, and_
from decimal import Decimal

from extensions import db
from models import (
    Wing,
    AcademicYear,
    Class,
    Subject,
    Teacher,
    Student,
    User,
    StudentApplication,
    LeaveRequest,
    AuditLog,
    Achievement,
    Attendance,
    AttendanceEntry,
    Circular,
    InMail,
    IdeaSubmission,
    PeerReport,
    PeerPost,
    PeerReply,
    TopicChallenge,
    TopicChallengeSubmission,
    Competition,
    CompetitionSubmission,
    TopicChallengeSubmission,
    StudentStateSignal,
    LibraryBook,
    LibraryIssue,
    Result,
    CafeteriaTransaction,
    SchoolHoliday,
)
from school_defaults import ensure_defaults, CLASS_ORDER, get_current_year
from models.user import (
    ROLE_ADMIN,
    ROLE_PRINCIPAL,
    ROLE_COORDINATOR,
    ROLE_TEACHER,
    ROLE_STUDENT,
    ROLE_LIBRARIAN,
)
from rbac import roles_required

admin_bp = Blueprint("admin", __name__)


def save_upload(file_storage, subdir):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], subdir)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    file_storage.save(path)
    return path.replace("\\", "/")


def _coordinator_wing():
    if current_user.role != ROLE_COORDINATOR:
        return None
    return Wing.query.filter_by(coordinator_id=current_user.id).first()


def _apply_wing_scope(query, model):
    wing = _coordinator_wing()
    if not wing:
        return query
    return query.filter(model.wing_id == wing.id)


def _log_event(action, entity_type, entity_id=None, metadata=None):
    log = AuditLog(
        actor_id=current_user.id if current_user.is_authenticated else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        meta=metadata or {},
    )
    db.session.add(log)


def _library_overdue_days(issue, today_value):
    if issue.status == "returned":
        return 0
    if not issue.due_on or issue.due_on >= today_value:
        return 0
    return (today_value - issue.due_on).days


def _library_suggested_fine(issue, today_value):
    # Simple default policy: 5 currency units per overdue day.
    overdue_days = _library_overdue_days(issue, today_value)
    if overdue_days <= 0:
        return Decimal("0.00")
    return Decimal(overdue_days) * Decimal("5.00")


def _safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _percent_drop(current_value, previous_value):
    current_value = _safe_float(current_value, 0.0)
    previous_value = _safe_float(previous_value, 0.0)
    if previous_value <= 0:
        return 0.0
    return max(((previous_value - current_value) / previous_value) * 100.0, 0.0)


def _compute_non_academic_signals(student_ids, days=30):
    if not student_ids:
        return {}

    today_value = date.today()
    current_start = today_value - timedelta(days=days - 1)
    previous_end = current_start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=days - 1)

    base = {
        sid: {
            "cafeteria_current": 0.0,
            "cafeteria_previous": 0.0,
            "library_current": 0,
            "library_previous": 0,
            "extra_current": 0,
            "extra_previous": 0,
            "academic_current": None,
            "academic_previous": None,
        }
        for sid in student_ids
    }

    cafeteria_rows = (
        db.session.query(
            CafeteriaTransaction.student_id,
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                CafeteriaTransaction.transaction_date >= current_start,
                                CafeteriaTransaction.transaction_date <= today_value,
                            ),
                            CafeteriaTransaction.amount,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("current_total"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                CafeteriaTransaction.transaction_date >= previous_start,
                                CafeteriaTransaction.transaction_date <= previous_end,
                            ),
                            CafeteriaTransaction.amount,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("previous_total"),
        )
        .filter(CafeteriaTransaction.student_id.in_(student_ids))
        .group_by(CafeteriaTransaction.student_id)
        .all()
    )
    for row in cafeteria_rows:
        base[row.student_id]["cafeteria_current"] = _safe_float(row.current_total, 0.0)
        base[row.student_id]["cafeteria_previous"] = _safe_float(row.previous_total, 0.0)

    library_rows = (
        db.session.query(
            LibraryIssue.student_id,
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                LibraryIssue.issued_on >= current_start,
                                LibraryIssue.issued_on <= today_value,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("current_count"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                LibraryIssue.issued_on >= previous_start,
                                LibraryIssue.issued_on <= previous_end,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("previous_count"),
        )
        .filter(LibraryIssue.student_id.in_(student_ids))
        .group_by(LibraryIssue.student_id)
        .all()
    )
    for row in library_rows:
        base[row.student_id]["library_current"] = int(row.current_count or 0)
        base[row.student_id]["library_previous"] = int(row.previous_count or 0)

    comp_rows = (
        db.session.query(
            CompetitionSubmission.student_id,
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                func.date(CompetitionSubmission.submitted_at) >= current_start,
                                func.date(CompetitionSubmission.submitted_at) <= today_value,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("current_count"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                func.date(CompetitionSubmission.submitted_at) >= previous_start,
                                func.date(CompetitionSubmission.submitted_at) <= previous_end,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("previous_count"),
        )
        .filter(CompetitionSubmission.student_id.in_(student_ids))
        .group_by(CompetitionSubmission.student_id)
        .all()
    )
    for row in comp_rows:
        base[row.student_id]["extra_current"] += int(row.current_count or 0)
        base[row.student_id]["extra_previous"] += int(row.previous_count or 0)

    challenge_rows = (
        db.session.query(
            TopicChallengeSubmission.student_id,
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                func.date(TopicChallengeSubmission.created_at) >= current_start,
                                func.date(TopicChallengeSubmission.created_at) <= today_value,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("current_count"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                func.date(TopicChallengeSubmission.created_at) >= previous_start,
                                func.date(TopicChallengeSubmission.created_at) <= previous_end,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("previous_count"),
        )
        .filter(TopicChallengeSubmission.student_id.in_(student_ids))
        .group_by(TopicChallengeSubmission.student_id)
        .all()
    )
    for row in challenge_rows:
        base[row.student_id]["extra_current"] += int(row.current_count or 0)
        base[row.student_id]["extra_previous"] += int(row.previous_count or 0)

    achievement_rows = (
        db.session.query(
            Achievement.student_id,
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Achievement.event_date >= current_start,
                                Achievement.event_date <= today_value,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("current_count"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            and_(
                                Achievement.event_date >= previous_start,
                                Achievement.event_date <= previous_end,
                            ),
                            1,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("previous_count"),
        )
        .filter(Achievement.student_id.in_(student_ids))
        .group_by(Achievement.student_id)
        .all()
    )
    for row in achievement_rows:
        base[row.student_id]["extra_current"] += int(row.current_count or 0)
        base[row.student_id]["extra_previous"] += int(row.previous_count or 0)

    percentage_expr = (Result.marks_obtained * 100.0) / func.nullif(Result.max_marks, 0)
    result_current_rows = (
        db.session.query(Result.student_id, func.avg(percentage_expr).label("avg_percent"))
        .filter(
            Result.student_id.in_(student_ids),
            func.date(Result.created_at) >= current_start,
            func.date(Result.created_at) <= today_value,
        )
        .group_by(Result.student_id)
        .all()
    )
    for row in result_current_rows:
        base[row.student_id]["academic_current"] = _safe_float(row.avg_percent, None)

    result_previous_rows = (
        db.session.query(Result.student_id, func.avg(percentage_expr).label("avg_percent"))
        .filter(
            Result.student_id.in_(student_ids),
            func.date(Result.created_at) >= previous_start,
            func.date(Result.created_at) <= previous_end,
        )
        .group_by(Result.student_id)
        .all()
    )
    for row in result_previous_rows:
        base[row.student_id]["academic_previous"] = _safe_float(row.avg_percent, None)

    signals = {}
    for student_id, row in base.items():
        cafeteria_drop = _percent_drop(row["cafeteria_current"], row["cafeteria_previous"])
        library_drop = _percent_drop(row["library_current"], row["library_previous"])
        extracurricular_drop = _percent_drop(row["extra_current"], row["extra_previous"])

        academic_current = row["academic_current"]
        academic_previous = row["academic_previous"]
        academic_drop = 0.0
        academic_decline = False
        if academic_current is not None and academic_previous is not None:
            academic_drop = max(academic_previous - academic_current, 0.0)
            academic_decline = academic_drop >= 8.0

        reasons = []
        if cafeteria_drop >= 40.0:
            reasons.append(f"Cafeteria spending down {cafeteria_drop:.1f}%")
        if library_drop >= 40.0:
            reasons.append(f"Library visits down {library_drop:.1f}%")
        if extracurricular_drop >= 50.0:
            reasons.append(f"Extracurricular participation down {extracurricular_drop:.1f}%")

        signals[student_id] = {
            "cafeteria_current": row["cafeteria_current"],
            "cafeteria_previous": row["cafeteria_previous"],
            "library_current": row["library_current"],
            "library_previous": row["library_previous"],
            "extra_current": row["extra_current"],
            "extra_previous": row["extra_previous"],
            "academic_current": academic_current,
            "academic_previous": academic_previous,
            "academic_drop": academic_drop,
            "academic_decline": academic_decline,
            "cafeteria_drop": cafeteria_drop,
            "library_drop": library_drop,
            "extracurricular_drop": extracurricular_drop,
            "reasons": reasons,
            "warning_score": len(reasons) + (1 if academic_decline else 0),
            "is_flagged": academic_decline and bool(reasons),
            "window_label": f"{current_start} to {today_value}",
        }

    return signals


@admin_bp.route("/")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def dashboard():
    ensure_defaults()
    today_value = date.today()
    heatmap_start = date(today_value.year, 1, 1)
    heatmap_end = heatmap_start + timedelta(days=364)
    attendance_rows = (
        db.session.query(
            Attendance.date,
            func.count(AttendanceEntry.id),
            func.sum(case((AttendanceEntry.status.in_(["present", "late"]), 1), else_=0)),
        )
        .join(AttendanceEntry, AttendanceEntry.attendance_id == Attendance.id)
        .filter(Attendance.date >= heatmap_start, Attendance.date <= heatmap_end)
        .group_by(Attendance.date)
        .all()
    )
    attendance_by_date = {
        row_date: round((attended or 0) * 100 / total)
        for row_date, total, attended in attendance_rows if total
    }
    holiday_dates = {row.date for row in SchoolHoliday.query.filter(SchoolHoliday.date >= heatmap_start, SchoolHoliday.date <= heatmap_end).all()}
    attendance_heatmap = []
    demo_heatmap = os.getenv("DEMO_HEATMAP", "").strip().lower() in {"1", "true", "yes", "on"}
    for day_offset in range(365):
        day = heatmap_start + timedelta(days=day_offset)
        percentage = attendance_by_date.get(day)
        is_holiday = day in holiday_dates
        is_demo = False
        if demo_heatmap and day < today_value and percentage is None and not is_holiday:
            demo_seed = (day.toordinal() * 1103515245 + 12345) & 0x7FFFFFFF
            if day.weekday() in (5, 6) or demo_seed % 31 == 0:
                is_holiday = True
            else:
                percentage = 72 + (demo_seed % 29)
            is_demo = True
        level = 0
        if percentage is not None:
            level = 1 if percentage < 75 else 2 if percentage < 85 else 3 if percentage < 95 else 4
        attendance_heatmap.append({"date": day.isoformat(), "day_number": day_offset + 1, "percentage": percentage, "level": level, "is_holiday": is_holiday, "is_future": day > today_value, "is_demo": is_demo})
    total_students = Student.query.count()
    total_teachers = Teacher.query.count()
    pending_apps = StudentApplication.query.filter_by(status="pending").count()
    pending_leaves = LeaveRequest.query.filter_by(status="pending").count()
    approvals = StudentApplication.query.filter_by(status="pending").order_by(StudentApplication.created_at.desc()).limit(5).all()
    leaves = LeaveRequest.query.filter_by(status="pending").order_by(LeaveRequest.created_at.desc()).limit(5).all()

    class_query = _apply_wing_scope(Class.query, Class)
    scoped_class_ids = [row.id for row in class_query.with_entities(Class.id).all()]
    students_query = Student.query.filter(Student.status == "active")
    if scoped_class_ids:
        students_query = students_query.filter(Student.class_id.in_(scoped_class_ids))
    elif _coordinator_wing():
        students_query = students_query.filter(False)
    scoped_student_ids = [row.id for row in students_query.with_entities(Student.id).all()]
    warning_map = _compute_non_academic_signals(scoped_student_ids)
    flagged_students = sum(1 for row in warning_map.values() if row["is_flagged"])

    return render_template(
        "admin/dashboard.html",
        total_students=total_students,
        total_teachers=total_teachers,
        pending_apps=pending_apps,
        pending_leaves=pending_leaves,
        approvals=approvals,
        leaves=leaves,
        flagged_students=flagged_students,
        attendance_heatmap=attendance_heatmap,
    )


@admin_bp.route("/wings", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def wings():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        coordinator_id = request.form.get("coordinator_id") or None
        if not name:
            flash("Wing name is required.", "error")
        else:
            wing = Wing(name=name, coordinator_id=coordinator_id)
            db.session.add(wing)
            db.session.commit()
            _log_event("create_wing", "wing", wing.id, {"name": name})
            flash("Wing created.", "success")
            return redirect(url_for("admin.wings"))
    users = User.query.filter(User.role == ROLE_COORDINATOR).all()
    wings_list = Wing.query.order_by(Wing.name).all()
    return render_template("admin/wings.html", wings=wings_list, coordinators=users)


@admin_bp.route("/academic-years", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def academic_years():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        is_current = bool(request.form.get("is_current"))
        if not name or not start_date or not end_date:
            flash("All fields are required.", "error")
        else:
            year = AcademicYear(
                name=name,
                start_date=datetime.strptime(start_date, "%Y-%m-%d").date(),
                end_date=datetime.strptime(end_date, "%Y-%m-%d").date(),
                is_current=is_current,
            )
            if is_current:
                AcademicYear.query.update({AcademicYear.is_current: False})
            db.session.add(year)
            db.session.commit()
            _log_event("create_academic_year", "academic_year", year.id, {"name": name})
            flash("Academic year created.", "success")
            return redirect(url_for("admin.academic_years"))
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template("admin/academic_years.html", years=years)


@admin_bp.route("/classes", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def classes():
    ensure_defaults()
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        section = request.form.get("section", "").strip()
        wing_id = request.form.get("wing_id")
        academic_year_id = request.form.get("academic_year_id")
        if not name or not section or not wing_id or not academic_year_id:
            flash("All fields are required.", "error")
        else:
            grade_level = None
            for order, (class_name, _) in enumerate(CLASS_ORDER):
                if class_name == name:
                    grade_level = order
                    break
            new_class = Class(
                name=name,
                section=section,
                grade_level=grade_level,
                wing_id=wing_id,
                academic_year_id=academic_year_id,
            )
            db.session.add(new_class)
            db.session.commit()
            _log_event("create_class", "class", new_class.id, {"name": name, "section": section})
            flash("Class created.", "success")
            return redirect(url_for("admin.classes"))
    classes_list = _apply_wing_scope(Class.query, Class).order_by(Class.name, Class.section).all()
    wings = Wing.query.order_by(Wing.name).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template(
        "admin/classes.html",
        classes=classes_list,
        wings=wings,
        years=years,
    )


@admin_bp.route("/subjects", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def subjects():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        code = request.form.get("code", "").strip()
        wing_id = request.form.get("wing_id")
        academic_year_id = request.form.get("academic_year_id") or None
        if not name or not wing_id:
            flash("Name and wing are required.", "error")
        else:
            subject = Subject(
                name=name,
                code=code or None,
                wing_id=wing_id,
                academic_year_id=academic_year_id,
            )
            db.session.add(subject)
            db.session.commit()
            _log_event("create_subject", "subject", subject.id, {"name": name})
            flash("Subject created.", "success")
            return redirect(url_for("admin.subjects"))
    subjects_list = _apply_wing_scope(Subject.query, Subject).order_by(Subject.name).all()
    wings = Wing.query.order_by(Wing.name).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template(
        "admin/subjects.html",
        subjects=subjects_list,
        wings=wings,
        years=years,
    )


@admin_bp.route("/teachers", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def teachers():
    if request.method == "POST":
        # Recover safely if a previous request left the transaction in failed state.
        db.session.rollback()
        employee_code = request.form.get("employee_code", "").strip()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        phone = request.form.get("phone", "").strip()
        wing_id = request.form.get("wing_id")
        user_id = request.form.get("user_id") or None
        photo = save_upload(request.files.get("photo"), "teachers")
        if not employee_code or not full_name or not wing_id:
            flash("Employee code, name, and wing are required.", "error")
        else:
            try:
                if not user_id and email:
                    with db.session.no_autoflush:
                        existing_user = User.query.filter(func.lower(User.email) == email).first()
                    if existing_user:
                        if existing_user.role != ROLE_TEACHER:
                            flash("This email already exists with a non-teacher account. Use a different email.", "error")
                            return redirect(url_for("admin.teachers"))
                        user_id = existing_user.id
                    elif password:
                        user = User(full_name=full_name, email=email, role=ROLE_TEACHER, is_active=True)
                        user.set_password(password)
                        db.session.add(user)
                        db.session.flush()
                        user_id = user.id
                    else:
                        flash("Password is required for a new teacher login.", "error")
                        return redirect(url_for("admin.teachers"))
                if user_id and Teacher.query.filter_by(user_id=user_id).first():
                    flash("This user is already linked to another teacher profile.", "error")
                    return redirect(url_for("admin.teachers"))
                teacher = Teacher(
                    employee_code=employee_code,
                    full_name=full_name,
                    email=email or None,
                    phone=phone or None,
                    wing_id=wing_id,
                    user_id=user_id,
                    photo_path=photo,
                )
                db.session.add(teacher)
                db.session.commit()
                _log_event("create_teacher", "teacher", teacher.id, {"employee_code": employee_code})
                flash("Teacher created.", "success")
                return redirect(url_for("admin.teachers"))
            except IntegrityError:
                db.session.rollback()
                flash("Teacher could not be created due to duplicate data (email/employee code).", "error")
                return redirect(url_for("admin.teachers"))
    teachers_list = _apply_wing_scope(Teacher.query, Teacher).order_by(Teacher.full_name).all()
    wings = Wing.query.order_by(Wing.name).all()
    users = User.query.filter(User.role == ROLE_TEACHER).all()
    return render_template(
        "admin/teachers.html",
        teachers=teachers_list,
        wings=wings,
        users=users,
    )


@admin_bp.route("/students", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def students():
    if request.method == "POST":
        db.session.rollback()
        admission_no = request.form.get("admission_no", "").strip()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        gender = request.form.get("gender", "").strip()
        dob = request.form.get("dob")
        guardian_name = request.form.get("guardian_name", "").strip()
        guardian_phone = request.form.get("guardian_phone", "").strip()
        address = request.form.get("address", "").strip()
        class_id = request.form.get("class_id")
        academic_year_id = request.form.get("academic_year_id")
        user_id = request.form.get("user_id") or None
        photo = save_upload(request.files.get("photo"), "students")
        if not admission_no or not full_name or not class_id or not academic_year_id:
            flash("Admission no, name, class, and academic year are required.", "error")
        elif not user_id and (not email or not password):
            flash("Provide email + password or link an existing student user.", "error")
        else:
            try:
                if not user_id and email and password:
                    with db.session.no_autoflush:
                        existing_user = User.query.filter(func.lower(User.email) == email).first()
                    if existing_user:
                        if existing_user.role != ROLE_STUDENT:
                            flash("This email already exists with a non-student account. Use a different email.", "error")
                            return redirect(url_for("admin.students"))
                        user_id = existing_user.id
                    else:
                        user = User(full_name=full_name, email=email, role=ROLE_STUDENT, is_active=True)
                        user.set_password(password)
                        db.session.add(user)
                        db.session.flush()
                        user_id = user.id
                if user_id and Student.query.filter_by(user_id=user_id).first():
                    flash("This user is already linked to another student profile.", "error")
                    return redirect(url_for("admin.students"))
                student = Student(
                    admission_no=admission_no,
                    roll_no=roll_no or None,
                    full_name=full_name,
                    gender=gender or None,
                    dob=datetime.strptime(dob, "%Y-%m-%d").date() if dob else None,
                    guardian_name=guardian_name or None,
                    guardian_phone=guardian_phone or None,
                    address=address or None,
                    class_id=class_id,
                    academic_year_id=academic_year_id,
                    user_id=user_id,
                    photo_path=photo,
                )
                db.session.add(student)
                db.session.commit()
                _log_event("create_student", "student", student.id, {"admission_no": admission_no})
                flash("Student created.", "success")
                return redirect(url_for("admin.students"))
            except IntegrityError:
                db.session.rollback()
                flash("Student could not be created due to duplicate data (email/admission no).", "error")
                return redirect(url_for("admin.students"))
    current_year = get_current_year()
    if _coordinator_wing():
        class_query = _apply_wing_scope(Class.query, Class)
        if current_year:
            class_query = class_query.filter_by(academic_year_id=current_year.id)
        class_ids = [c.id for c in class_query.all()]
        students_list = Student.query.filter(Student.class_id.in_(class_ids)).order_by(Student.full_name).all()
        classes_list = Class.query.filter(Class.id.in_(class_ids)).order_by(Class.name, Class.section).all()
    else:
        students_list = Student.query.order_by(Student.full_name).all()
        if current_year:
            classes_list = Class.query.filter_by(academic_year_id=current_year.id).order_by(Class.name, Class.section).all()
        else:
            classes_list = Class.query.order_by(Class.name, Class.section).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    users = User.query.filter(User.role == ROLE_STUDENT).all()
    return render_template(
        "admin/students.html",
        students=students_list,
        classes=classes_list,
        years=years,
        users=users,
    )


@admin_bp.route("/students/<int:student_id>")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def student_profile(student_id):
    student = Student.query.get_or_404(student_id)
    achievements = Achievement.query.filter_by(student_id=student_id).order_by(Achievement.event_date.desc()).all()
    signal_map = _compute_non_academic_signals([student_id])
    signal = signal_map.get(student_id)
    recent_cafeteria = (
        CafeteriaTransaction.query.filter_by(student_id=student_id)
        .order_by(CafeteriaTransaction.transaction_date.desc(), CafeteriaTransaction.transaction_at.desc())
        .limit(10)
        .all()
    )
    recent_library = (
        LibraryIssue.query.filter_by(student_id=student_id)
        .order_by(LibraryIssue.issued_on.desc(), LibraryIssue.id.desc())
        .limit(10)
        .all()
    )
    return render_template(
        "admin/student_profile.html",
        student=student,
        achievements=achievements,
        signal=signal,
        recent_cafeteria=recent_cafeteria,
        recent_library=recent_library,
    )


@admin_bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    classes_query = _apply_wing_scope(Class.query, Class)
    classes = classes_query.order_by(Class.name, Class.section).all()
    allowed_class_ids = {row.id for row in classes}
    if _coordinator_wing() and student.class_id not in allowed_class_ids:
        abort(403)
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()

    if request.method == "POST":
        admission_no = request.form.get("admission_no", "").strip()
        full_name = request.form.get("full_name", "").strip()
        class_id = request.form.get("class_id", type=int)
        academic_year_id = request.form.get("academic_year_id", type=int)
        dob_value = request.form.get("dob", "").strip()
        if not admission_no or not full_name or not class_id or not academic_year_id:
            flash("Admission number, name, class, and academic year are required.", "error")
        elif class_id not in allowed_class_ids:
            abort(403)
        else:
            try:
                student.admission_no = admission_no
                student.full_name = full_name
                student.roll_no = request.form.get("roll_no", "").strip() or None
                student.gender = request.form.get("gender", "").strip() or None
                student.dob = datetime.strptime(dob_value, "%Y-%m-%d").date() if dob_value else None
                student.guardian_name = request.form.get("guardian_name", "").strip() or None
                student.guardian_phone = request.form.get("guardian_phone", "").strip() or None
                student.address = request.form.get("address", "").strip() or None
                student.class_id = class_id
                student.academic_year_id = academic_year_id
                student.status = request.form.get("status", "active").strip() or "active"
                student.is_alumni = request.form.get("is_alumni") == "1"
                photo = save_upload(request.files.get("photo"), "students")
                if photo:
                    student.photo_path = photo
                if student.user:
                    email = request.form.get("email", "").strip().lower()
                    if not email:
                        flash("A linked login account must have an email address.", "error")
                        return render_template("admin/student_edit.html", student=student, classes=classes, years=years)
                    student.user.full_name = full_name
                    student.user.email = email
                    student.user.is_active = request.form.get("account_active") == "1"
                db.session.commit()
                _log_event("edit_student", "student", student.id, {"admission_no": admission_no})
                flash("Student record updated.", "success")
                return redirect(url_for("admin.student_profile", student_id=student.id))
            except (IntegrityError, ValueError):
                db.session.rollback()
                flash("Could not update the student. Check the date and ensure email and admission number are unique.", "error")
    return render_template("admin/student_edit.html", student=student, classes=classes, years=years)


@admin_bp.route("/non-academic-warning-signs")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def non_academic_warning_signs():
    ensure_defaults()

    class_id = request.args.get("class_id", type=int)
    show_all = request.args.get("show_all", "").strip().lower() == "1"

    classes_query = _apply_wing_scope(Class.query, Class)
    current_year = get_current_year()
    if current_year:
        classes_query = classes_query.filter(Class.academic_year_id == current_year.id)
    classes = classes_query.order_by(Class.grade_level, Class.name, Class.section).all()

    students_query = Student.query.filter(Student.status == "active")
    allowed_class_ids = [c.id for c in classes]
    if class_id:
        students_query = students_query.filter(Student.class_id == class_id)
    elif allowed_class_ids:
        students_query = students_query.filter(Student.class_id.in_(allowed_class_ids))
    elif _coordinator_wing():
        students_query = students_query.filter(False)
    students = students_query.order_by(Student.full_name).all()
    student_ids = [s.id for s in students]

    signal_map = _compute_non_academic_signals(student_ids)
    rows = []
    for student in students:
        signal = signal_map.get(student.id)
        if not signal:
            continue
        if not show_all and not signal["is_flagged"]:
            continue
        rows.append({"student": student, "signal": signal})
    rows.sort(
        key=lambda x: (
            x["signal"]["is_flagged"],
            x["signal"]["warning_score"],
            x["signal"]["academic_drop"],
        ),
        reverse=True,
    )

    return render_template(
        "admin/non_academic_warning_signs.html",
        classes=classes,
        selected_class_id=class_id,
        show_all=show_all,
        rows=rows,
        flagged_count=sum(1 for row in rows if row["signal"]["is_flagged"]),
    )


@admin_bp.route("/api/cafeteria/transactions", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR, ROLE_LIBRARIAN)
def create_cafeteria_transaction():
    payload = request.get_json(silent=True)
    try:
        if isinstance(payload, dict):
            student_id = int(payload.get("student_id")) if payload.get("student_id") is not None else None
            amount = float(payload.get("amount")) if payload.get("amount") is not None else None
            source = payload.get("source") or "pos"
            reference = payload.get("reference") or None
            notes = payload.get("notes") or None
            txn_date_raw = payload.get("transaction_date") or None
        else:
            payload = request.form
            student_id = payload.get("student_id", type=int)
            amount = payload.get("amount", type=float)
            source = payload.get("source") or "pos"
            reference = payload.get("reference") or None
            notes = payload.get("notes") or None
            txn_date_raw = payload.get("transaction_date") or None
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "invalid_payload"}), 400

    student = Student.query.get(student_id) if student_id else None
    if not student:
        return jsonify({"ok": False, "error": "invalid_student"}), 400
    if amount is None or amount <= 0:
        return jsonify({"ok": False, "error": "invalid_amount"}), 400

    txn_date = date.today()
    if txn_date_raw:
        try:
            txn_date = datetime.strptime(str(txn_date_raw), "%Y-%m-%d").date()
        except ValueError:
            return jsonify({"ok": False, "error": "invalid_transaction_date"}), 400

    txn = CafeteriaTransaction(
        student_id=student.id,
        amount=amount,
        transaction_date=txn_date,
        source=str(source).strip().lower()[:30] or "pos",
        reference=str(reference).strip()[:100] if reference else None,
        notes=str(notes).strip()[:255] if notes else None,
        created_by=current_user.id,
    )
    db.session.add(txn)
    db.session.commit()
    _log_event(
        "create_cafeteria_transaction",
        "cafeteria_transaction",
        txn.id,
        {"student_id": student.id, "amount": float(amount), "source": txn.source},
    )
    db.session.commit()
    return jsonify({"ok": True, "id": txn.id})


@admin_bp.route("/students/<int:student_id>/delete", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    _log_event("delete_student", "student", student_id)
    flash("Student deleted.", "success")
    return redirect(url_for("admin.students"))


@admin_bp.route("/users", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN)
def users():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role")
        password = request.form.get("password", "").strip()
        if not full_name or not email or not role or not password:
            flash("All fields are required.", "error")
        else:
            user = User(full_name=full_name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("User created.", "success")
            return redirect(url_for("admin.users"))
    users_list = User.query.order_by(User.full_name).all()
    roles = [
        ROLE_ADMIN,
        ROLE_PRINCIPAL,
        ROLE_COORDINATOR,
        ROLE_TEACHER,
        ROLE_STUDENT,
        ROLE_LIBRARIAN,
    ]
    return render_template("admin/users.html", users=users_list, roles=roles)


@admin_bp.route("/staff", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN)
def staff():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role")
        password = request.form.get("password", "").strip()
        if not full_name or not email or not role or not password:
            flash("All fields are required.", "error")
        else:
            user = User(full_name=full_name, email=email, role=role, is_active=True)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            _log_event("create_staff", "user", user.id, {"role": role})
            flash("Staff account created.", "success")
            return redirect(url_for("admin.staff"))
    staff_users = User.query.filter(
        User.role.in_([ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR, ROLE_LIBRARIAN])
    ).order_by(User.full_name).all()
    roles = [ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR, ROLE_LIBRARIAN]
    return render_template("admin/staff.html", users=staff_users, roles=roles)


@admin_bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN)
def reset_user_password(user_id):
    user = User.query.get_or_404(user_id)
    new_password = request.form.get("new_password", "").strip()
    if not new_password:
        flash("Password is required.", "error")
    else:
        user.set_password(new_password)
        db.session.commit()
        flash("Password reset.", "success")
    return redirect(url_for("admin.users"))


def _current_academic_year_id():
    current_year = AcademicYear.query.filter_by(is_current=True).first()
    if current_year:
        return current_year.id
    latest = AcademicYear.query.order_by(AcademicYear.start_date.desc()).first()
    return latest.id if latest else None


@admin_bp.route("/student-approvals", methods=["GET"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def student_approvals():
    ensure_defaults()
    pending = StudentApplication.query.filter_by(status="pending").all()
    current_year = get_current_year()
    classes_query = _apply_wing_scope(Class.query, Class)
    if current_year:
        classes_query = classes_query.filter_by(academic_year_id=current_year.id)
    classes = classes_query.order_by(Class.name, Class.section).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template(
        "admin/student_approvals.html",
        pending=pending,
        classes=classes,
        years=years,
        current_year_id=_current_academic_year_id(),
    )


@admin_bp.route("/student-approvals/<int:app_id>/approve", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def approve_student(app_id):
    app = StudentApplication.query.get_or_404(app_id)
    class_id = request.form.get("class_id")
    academic_year_id = request.form.get("academic_year_id")
    admission_no = request.form.get("admission_no", "").strip()
    if not class_id or not academic_year_id:
        flash("Class and academic year are required.", "error")
        return redirect(url_for("admin.student_approvals"))
    if _coordinator_wing():
        wing = _coordinator_wing()
        cls = Class.query.get(class_id)
        if not cls or cls.wing_id != wing.id:
            flash("You can only approve within your wing.", "error")
            return redirect(url_for("admin.student_approvals"))
    user = app.user
    if not admission_no:
        admission_no = f"ADM-{user.id}"
    student = Student(
        admission_no=admission_no,
        full_name=app.full_name or user.full_name,
        gender=app.gender,
        dob=app.dob,
        guardian_name=app.guardian_name,
        guardian_phone=app.guardian_phone,
        address=app.address,
        photo_path=app.photo_path,
        user_id=user.id,
        class_id=class_id,
        academic_year_id=academic_year_id,
        status="active",
    )
    user.is_active = True
    app.status = "approved"
    db.session.add(student)
    db.session.commit()
    _log_event("approve_student", "student_application", app.id, {"student_id": student.id})
    flash("Student approved and enrolled.", "success")
    return redirect(url_for("admin.student_approvals"))


@admin_bp.route("/student-approvals/<int:app_id>/reject", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def reject_student(app_id):
    app = StudentApplication.query.get_or_404(app_id)
    app.status = "rejected"
    db.session.commit()
    _log_event("reject_student", "student_application", app.id)
    flash("Student application rejected.", "success")
    return redirect(url_for("admin.student_approvals"))


@admin_bp.route("/student-promotion", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def student_promotion():
    ensure_defaults()
    current_year = get_current_year()
    current_year_id = current_year.id if current_year else None
    _, next_year = ensure_defaults()
    next_year_id = next_year.id if next_year else None
    if _coordinator_wing():
        class_ids = [c.id for c in _apply_wing_scope(Class.query, Class).all()]
        student_query = Student.query.filter(Student.class_id.in_(class_ids), Student.is_alumni == False)
        students = student_query.order_by(Student.full_name).all()
        classes_current = Class.query.filter(Class.id.in_(class_ids))
        classes_next = Class.query.filter(Class.id.in_(class_ids))
        if current_year_id:
            classes_current = classes_current.filter(Class.academic_year_id == current_year_id)
        if next_year_id:
            classes_next = classes_next.filter(Class.academic_year_id == next_year_id)
        classes_current = classes_current.order_by(Class.name, Class.section).all()
        classes_next = classes_next.order_by(Class.name, Class.section).all()
    else:
        student_query = Student.query.filter(Student.is_alumni == False)
        students = student_query.order_by(Student.full_name).all()
        classes_current = Class.query
        classes_next = Class.query
        if current_year_id:
            classes_current = classes_current.filter(Class.academic_year_id == current_year_id)
        if next_year_id:
            classes_next = classes_next.filter(Class.academic_year_id == next_year_id)
        classes_current = classes_current.order_by(Class.name, Class.section).all()
        classes_next = classes_next.order_by(Class.name, Class.section).all()
    if not classes_current and current_year_id:
        classes_current = Class.query.filter_by(academic_year_id=current_year_id).order_by(Class.name, Class.section).all()
    if not classes_next and next_year_id:
        classes_next = Class.query.filter_by(academic_year_id=next_year_id).order_by(Class.name, Class.section).all()
    if not classes_current:
        classes_current = Class.query.order_by(Class.name, Class.section).all()
    if not classes_next:
        classes_next = Class.query.order_by(Class.name, Class.section).all()
    class_names_current = sorted({c.name for c in classes_current})
    class_names_next = sorted({c.name for c in classes_next})
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()

    # Hard consistency guard: student's academic year must always follow the linked class year.
    repaired = 0
    for s in students:
        if s.student_class and s.academic_year_id != s.student_class.academic_year_id:
            s.academic_year_id = s.student_class.academic_year_id
            repaired += 1
    if repaired:
        db.session.commit()
        flash(f"Repaired {repaired} student year mappings.", "success")

    if request.method == "POST":
        student_id = request.form.get("student_id")
        action = request.form.get("action")
        class_id = request.form.get("class_id")
        student = Student.query.get_or_404(student_id)
        if action == "promote":
            if not class_id:
                flash("Select new class to promote.", "error")
            else:
                target_class = Class.query.get(class_id)
                if not target_class:
                    flash("Selected class does not exist.", "error")
                    return redirect(url_for("admin.student_promotion"))
                student.class_id = target_class.id
                # Always derive academic year from selected class to avoid class/year mismatch.
                student.academic_year_id = target_class.academic_year_id
                student.status = "active"
                _log_event(
                    "promote_student",
                    "student",
                    student.id,
                    {"class_id": target_class.id, "year_id": target_class.academic_year_id},
                )
                flash("Student promoted.", "success")
        elif action == "demote":
            current_class = student.student_class
            if not current_class:
                flash("Current class missing for student.", "error")
            else:
                level = current_class.grade_level if current_class.grade_level is not None else _infer_grade_level(current_class.name)
                if level is None or level <= 0:
                    flash("Cannot demote this class further.", "error")
                else:
                    prev_class = Class.query.filter_by(
                        wing_id=current_class.wing_id,
                        section=current_class.section,
                        academic_year_id=current_class.academic_year_id,
                        grade_level=level - 1,
                    ).first()
                    if not prev_class:
                        flash("Previous class not found in this academic year/section.", "error")
                    else:
                        student.class_id = prev_class.id
                        student.academic_year_id = prev_class.academic_year_id
                        student.status = "active"
                        _log_event(
                            "demote_student",
                            "student",
                            student.id,
                            {"class_id": prev_class.id, "year_id": prev_class.academic_year_id},
                        )
                        flash("Student demoted.", "success")
        elif action == "fail":
            student.status = "failed"
            _log_event("fail_student", "student", student.id)
            flash("Student marked failed (remains in same class).", "success")
        elif action == "alumni":
            student.status = "passed_out"
            student.is_alumni = True
            _log_event("mark_alumni", "student", student.id)
            flash("Student marked as alumni.", "success")
        db.session.commit()
        return redirect(url_for("admin.student_promotion"))
    return render_template(
        "admin/student_promotion.html",
        students=students,
        classes_current=classes_current,
        classes_next=classes_next,
        class_names_current=class_names_current,
        class_names_next=class_names_next,
        years=years,
        current_year_id=_current_academic_year_id(),
    )


def _infer_grade_level(class_name):
    digits = "".join(ch for ch in class_name if ch.isdigit())
    return int(digits) if digits else None


@admin_bp.route("/student-promotion/auto", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def auto_promote_students():
    current_year, next_year = ensure_defaults()
    if not current_year or not next_year:
        flash("Set a current academic year and create the next year first.", "error")
        return redirect(url_for("admin.student_promotion"))
    updated = 0
    base_query = Student.query.filter_by(academic_year_id=current_year.id, is_alumni=False)
    if _coordinator_wing():
        class_ids = [c.id for c in _apply_wing_scope(Class.query, Class).all()]
        students = base_query.filter(Student.class_id.in_(class_ids)).all()
    else:
        students = base_query.all()
    for student in students:
        current_class = student.student_class
        level = current_class.grade_level if current_class.grade_level is not None else _infer_grade_level(current_class.name)
        if not level:
            continue
        if level >= 13:
            student.status = "passed_out"
            student.is_alumni = True
            updated += 1
            continue
        next_class = Class.query.filter_by(
            wing_id=current_class.wing_id,
            section=current_class.section,
            academic_year_id=next_year.id,
            grade_level=level + 1,
        ).first()
        if not next_class:
            continue
        student.class_id = next_class.id
        student.academic_year_id = next_year.id
        student.status = "active"
        updated += 1
    db.session.commit()
    _log_event("auto_promote", "students", None, {"updated": updated})
    flash(f"Auto promotion completed. Updated {updated} students.", "success")
    return redirect(url_for("admin.student_promotion"))


@admin_bp.route("/bulk-promote-class", methods=["POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def bulk_promote_class():
    current_year, next_year = ensure_defaults()
    class_id = request.form.get("class_id", type=int)
    if not class_id:
        flash("Select a class to promote.", "error")
        return redirect(url_for("admin.student_promotion"))
    current_class = Class.query.get_or_404(class_id)
    level = current_class.grade_level if current_class.grade_level is not None else _infer_grade_level(current_class.name)
    if not level:
        flash("Class grade level not set.", "error")
        return redirect(url_for("admin.student_promotion"))
    if level >= 13:
        flash("Class is already final year.", "error")
        return redirect(url_for("admin.student_promotion"))
    target_class = Class.query.filter_by(
        wing_id=current_class.wing_id,
        section=current_class.section,
        academic_year_id=next_year.id,
        grade_level=level + 1,
    ).first()
    if not target_class:
        flash("Target class not found for next year.", "error")
        return redirect(url_for("admin.student_promotion"))
    students = Student.query.filter_by(class_id=current_class.id, academic_year_id=current_year.id, is_alumni=False).all()
    for s in students:
        s.class_id = target_class.id
        s.academic_year_id = next_year.id
        s.status = "active"
    db.session.commit()
    _log_event("bulk_promote_class", "class", current_class.id, {"moved": len(students)})
    flash(f"Promoted {len(students)} students.", "success")
    return redirect(url_for("admin.student_promotion"))


@admin_bp.route("/search")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def admin_search():
    q = request.args.get("q", "").strip()
    students = []
    teachers = []
    if q:
        students = Student.query.filter(
            (Student.full_name.ilike(f"%{q}%")) | (Student.admission_no.ilike(f"%{q}%"))
        ).order_by(Student.full_name).limit(50).all()
        teachers = Teacher.query.filter(
            (Teacher.full_name.ilike(f"%{q}%")) | (Teacher.employee_code.ilike(f"%{q}%"))
        ).order_by(Teacher.full_name).limit(50).all()
    return render_template("admin/search.html", q=q, students=students, teachers=teachers)


@admin_bp.route("/audit")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def audit():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(200).all()
    return render_template("admin/audit.html", logs=logs)


@admin_bp.route("/export/students")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def export_students():
    rows = ["admission_no,full_name,class,section,academic_year,status"]
    for s in Student.query.order_by(Student.full_name).all():
        rows.append(
            f"{s.admission_no},{s.full_name},{s.student_class.name},{s.student_class.section},{s.academic_year.name},{s.status}"
        )
    csv_data = "\n".join(rows)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=students.csv"},
    )


@admin_bp.route("/circulars", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def admin_circulars():
    wings = Wing.query.order_by(Wing.name).all()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        wing_id = request.form.get("wing_id")
        if wing_id == "all":
            wing_id = None
        file_path = save_upload(request.files.get("file"), "circulars")
        if not title:
            flash("Title is required.", "error")
        else:
            circular = Circular(
                title=title,
                content=content or None,
                wing_id=wing_id,
                file_path=file_path,
                created_by=current_user.id,
            )
            db.session.add(circular)
            db.session.commit()
            _log_event("create_circular", "circular", circular.id, {"wing_id": wing_id})
            flash("Circular published.", "success")
            return redirect(url_for("admin.admin_circulars"))
    items = Circular.query.order_by(Circular.created_at.desc()).limit(50).all()
    return render_template("admin/circulars.html", wings=wings, items=items)


@admin_bp.route("/inmail", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN)
def inmail():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()
        if not subject or not body:
            flash("Subject and message are required.", "error")
        else:
            msg = InMail(subject=subject, body=body, created_by=current_user.id)
            db.session.add(msg)
            db.session.commit()
            _log_event("create_inmail", "inmail", msg.id, {"subject": subject})
            flash("Message sent to all users.", "success")
            return redirect(url_for("admin.inmail"))
    items = InMail.query.order_by(InMail.created_at.desc()).limit(200).all()
    return render_template("admin/inmail.html", items=items)


@admin_bp.route("/library/books", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def library_books():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()
        subject = request.form.get("subject", "").strip()
        shelf_code = request.form.get("shelf_code", "").strip()
        total_copies = request.form.get("total_copies", type=int) or 1
        if not title or not author:
            flash("Title and author are required.", "error")
        elif total_copies < 1:
            flash("Total copies must be at least 1.", "error")
        else:
            book = LibraryBook(
                title=title,
                author=author,
                isbn=isbn or None,
                subject=subject or None,
                shelf_code=shelf_code or None,
                total_copies=total_copies,
                available_copies=total_copies,
                status="active",
            )
            db.session.add(book)
            db.session.commit()
            flash("Library book added.", "success")
            return redirect(url_for("admin.library_books"))
    q = request.args.get("q", "").strip()
    books_query = LibraryBook.query
    if q:
        books_query = books_query.filter(
            (LibraryBook.title.ilike(f"%{q}%"))
            | (LibraryBook.author.ilike(f"%{q}%"))
            | (LibraryBook.isbn.ilike(f"%{q}%"))
        )
    books = books_query.order_by(LibraryBook.title.asc()).limit(300).all()
    return render_template("admin/library_books.html", books=books, q=q)


@admin_bp.route("/library/issues", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def library_issues():
    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action == "issue":
            book_id = request.form.get("book_id", type=int)
            borrower_type = request.form.get("borrower_type", "").strip()
            borrower_id = request.form.get("borrower_id", type=int)
            due_on = request.form.get("due_on", "").strip()
            if borrower_type not in ("student", "teacher") or not borrower_id or not due_on:
                flash("Book, borrower, and due date are required.", "error")
                return redirect(url_for("admin.library_issues"))
            book = LibraryBook.query.get_or_404(book_id)
            if book.available_copies <= 0:
                flash("No available copies for this book.", "error")
                return redirect(url_for("admin.library_issues"))
            issue = LibraryIssue(
                book_id=book.id,
                student_id=borrower_id if borrower_type == "student" else None,
                teacher_id=borrower_id if borrower_type == "teacher" else None,
                issued_by=current_user.id,
                issued_on=date.today(),
                due_on=datetime.strptime(due_on, "%Y-%m-%d").date(),
                status="issued",
            )
            book.available_copies -= 1
            db.session.add(issue)
            db.session.commit()
            flash("Book issued successfully.", "success")
            return redirect(url_for("admin.library_issues"))
        if action == "return":
            issue_id = request.form.get("issue_id", type=int)
            fine_amount = request.form.get("fine_amount", type=float) or 0
            issue = LibraryIssue.query.get_or_404(issue_id)
            if issue.status == "returned":
                flash("Book already returned.", "error")
                return redirect(url_for("admin.library_issues"))
            if fine_amount <= 0:
                fine_amount = float(_library_suggested_fine(issue, date.today()))
            issue.status = "returned"
            issue.returned_on = date.today()
            issue.fine_amount = fine_amount
            if issue.book:
                issue.book.available_copies += 1
                if issue.book.available_copies > issue.book.total_copies:
                    issue.book.available_copies = issue.book.total_copies
            db.session.commit()
            flash("Book returned.", "success")
            return redirect(url_for("admin.library_issues"))

    books = LibraryBook.query.filter_by(status="active").order_by(LibraryBook.title.asc()).all()
    students = Student.query.order_by(Student.full_name.asc()).limit(1000).all()
    teachers = Teacher.query.order_by(Teacher.full_name.asc()).limit(500).all()
    issues = LibraryIssue.query.order_by(LibraryIssue.created_at.desc()).limit(300).all()
    today_value = date.today()
    issue_meta = {
        issue.id: {
            "overdue_days": _library_overdue_days(issue, today_value),
            "suggested_fine": _library_suggested_fine(issue, today_value),
        }
        for issue in issues
    }
    return render_template(
        "admin/library_issues.html",
        books=books,
        students=students,
        teachers=teachers,
        issues=issues,
        issue_meta=issue_meta,
    )


@admin_bp.route("/ideas", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def ideas():
    if request.method == "POST":
        idea_id = request.form.get("idea_id", type=int)
        action = request.form.get("action")
        review_notes = request.form.get("review_notes", "").strip()
        idea = IdeaSubmission.query.get_or_404(idea_id)
        if action == "approve":
            idea.status = "approved"
            idea.reviewed_by = current_user.id
            idea.review_notes = review_notes or None
        elif action == "reject":
            idea.status = "rejected"
            idea.reviewed_by = current_user.id
            idea.review_notes = review_notes or None
        elif action == "needs_changes":
            idea.status = "needs_changes"
            idea.reviewed_by = current_user.id
            idea.review_notes = review_notes or None
        elif action == "feature":
            idea.is_featured = True
        elif action == "unfeature":
            idea.is_featured = False
        db.session.commit()
        return redirect(url_for("admin.ideas"))
    items = IdeaSubmission.query.order_by(IdeaSubmission.created_at.desc()).limit(200).all()
    return render_template("admin/ideas.html", items=items)


@admin_bp.route("/peer-reports", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def peer_reports():
    if request.method == "POST":
        report_id = request.form.get("report_id", type=int)
        action = request.form.get("action")
        report = PeerReport.query.get_or_404(report_id)
        if action == "dismiss":
            report.status = "reviewed"
            report.reviewed_by = current_user.id
            report.reviewed_at = datetime.utcnow()
        elif action == "hide_post" and report.target_type == "post":
            post = PeerPost.query.get(report.target_id)
            if post:
                post.status = "hidden"
            report.status = "reviewed"
            report.reviewed_by = current_user.id
            report.reviewed_at = datetime.utcnow()
        elif action == "hide_reply" and report.target_type == "reply":
            reply = PeerReply.query.get(report.target_id)
            if reply:
                reply.status = "hidden"
            report.status = "reviewed"
            report.reviewed_by = current_user.id
            report.reviewed_at = datetime.utcnow()
        db.session.commit()
        return redirect(url_for("admin.peer_reports"))
    items = PeerReport.query.order_by(PeerReport.created_at.desc()).limit(200).all()
    posts = {}
    replies = {}
    for report in items:
        if report.target_type == "post":
            post = PeerPost.query.get(report.target_id)
            if post:
                posts[post.id] = post
        elif report.target_type == "reply":
            reply = PeerReply.query.get(report.target_id)
            if reply:
                replies[reply.id] = reply
    return render_template("admin/peer_reports.html", items=items, posts=posts, replies=replies)


@admin_bp.route("/competitions", methods=["GET"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def competitions_view():
    items = Competition.query.order_by(Competition.created_at.desc()).all()
    return render_template("admin/competitions.html", items=items)


@admin_bp.route("/vidyasetu-challenges", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def vidyasetu_challenges():
    ensure_defaults()
    current_year = get_current_year()
    classes_query = _apply_wing_scope(Class.query, Class)
    if current_year:
        classes_query = classes_query.filter(Class.academic_year_id == current_year.id)
    classes = classes_query.order_by(Class.name, Class.section).all()

    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action == "create":
            class_id = request.form.get("class_id", type=int)
            title = request.form.get("title", "").strip()
            prompt = request.form.get("prompt", "").strip()
            week_start = request.form.get("week_start", "").strip()
            week_end = request.form.get("week_end", "").strip()
            if not class_id or not title or not prompt or not week_start or not week_end:
                flash("Class, title, prompt, and week dates are required.", "error")
            else:
                challenge = TopicChallenge(
                    class_id=class_id,
                    title=title,
                    prompt=prompt,
                    week_start=datetime.strptime(week_start, "%Y-%m-%d").date(),
                    week_end=datetime.strptime(week_end, "%Y-%m-%d").date(),
                    status="active",
                    created_by=current_user.id,
                )
                db.session.add(challenge)
                db.session.commit()
                flash("Weekly challenge created.", "success")
            return redirect(url_for("admin.vidyasetu_challenges"))
        if action == "close":
            challenge_id = request.form.get("challenge_id", type=int)
            challenge = TopicChallenge.query.get_or_404(challenge_id)
            challenge.status = "closed"
            db.session.commit()
            flash("Challenge closed.", "success")
            return redirect(url_for("admin.vidyasetu_challenges"))

    challenges = TopicChallenge.query.order_by(TopicChallenge.week_start.desc(), TopicChallenge.created_at.desc()).limit(200).all()
    submission_counts = {}
    if challenges:
        rows = (
            db.session.query(
                TopicChallengeSubmission.challenge_id,
                db.func.count(TopicChallengeSubmission.id),
            )
            .filter(TopicChallengeSubmission.challenge_id.in_([c.id for c in challenges]))
            .group_by(TopicChallengeSubmission.challenge_id)
            .all()
        )
        submission_counts = {challenge_id: count for challenge_id, count in rows}
    return render_template(
        "admin/vidyasetu_challenges.html",
        classes=classes,
        challenges=challenges,
        submission_counts=submission_counts,
    )




@admin_bp.route("/leave-approvals", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL)
def admin_leave_approvals():
    if request.method == "POST":
        leave_id = request.form.get("leave_id", type=int)
        action = request.form.get("action")
        leave = LeaveRequest.query.get_or_404(leave_id)
        requester = leave.requester
        if requester.role != ROLE_TEACHER:
            abort(403)
        if action == "approve":
            leave.status = "approved"
            leave.reviewed_by = current_user.id
        elif action == "reject":
            leave.status = "rejected"
            leave.reviewed_by = current_user.id
        db.session.commit()
        return redirect(url_for("admin.admin_leave_approvals"))
    items = LeaveRequest.query.join(User, LeaveRequest.requester_id == User.id).filter(
        User.role == ROLE_TEACHER
    ).order_by(LeaveRequest.created_at.desc()).limit(100).all()
    return render_template("admin/leave_approvals.html", items=items)


@admin_bp.route("/attendance-report")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def attendance_report():
    ensure_defaults()
    from calendar import monthrange
    from datetime import date

    year = request.args.get("year", type=int)
    month = request.args.get("month", type=int)
    class_id = request.args.get("class_id", type=int)

    today = date.today()
    if not year:
        year = today.year
    if not month:
        month = today.month

    current_year = get_current_year()
    current_year_id = current_year.id if current_year else None

    _, days_in_month = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    classes_query = _apply_wing_scope(Class.query, Class)
    if current_year_id:
        classes_query = classes_query.filter(Class.academic_year_id == current_year_id)
    if class_id:
        classes_query = classes_query.filter_by(id=class_id)
    classes = classes_query.order_by(Class.name, Class.section).all()

    entries = AttendanceEntry.query.join(Attendance, AttendanceEntry.attendance_id == Attendance.id).filter(
        Attendance.date >= start_date,
        Attendance.date <= end_date,
    ).all()

    stats = {}
    for e in entries:
        if class_id and e.attendance.class_id != class_id:
            continue
        key = (e.student_id, e.attendance.class_id)
        if key not in stats:
            stats[key] = {
                "student": e.student,
                "class": e.attendance.attendance_class,
                "present": 0,
                "absent": 0,
                "late": 0,
                "half_day": 0,
                "leave": 0,
            }
        if e.status in stats[key]:
            stats[key][e.status] += 1
    rows = list(stats.values())

    return render_template(
        "admin/attendance_report.html",
        classes=classes,
        rows=rows,
        year=year,
        month=month,
        selected_class_id=class_id,
    )


@admin_bp.route("/sss-analytics")
@login_required
@roles_required(ROLE_ADMIN, ROLE_PRINCIPAL, ROLE_COORDINATOR)
def sss_analytics():
    selected_month = request.args.get("month", "").strip()
    if selected_month:
        try:
            year_part, month_part = selected_month.split("-")
            report_year = int(year_part)
            report_month = int(month_part)
            month_start = date(report_year, report_month, 1)
        except (ValueError, TypeError):
            month_start = date.today().replace(day=1)
            selected_month = month_start.strftime("%Y-%m")
    else:
        month_start = date.today().replace(day=1)
        selected_month = month_start.strftime("%Y-%m")

    if month_start.month == 12:
        month_end = date(month_start.year + 1, 1, 1)
    else:
        month_end = date(month_start.year, month_start.month + 1, 1)

    class_query = _apply_wing_scope(Class.query, Class)
    class_rows = class_query.with_entities(Class.id, Class.name, Class.section, Class.wing_id).all()
    class_ids = [row[0] for row in class_rows]

    monthly_query = StudentStateSignal.query.join(Student, Student.id == StudentStateSignal.student_id).filter(
        StudentStateSignal.signal_date >= month_start,
        StudentStateSignal.signal_date < month_end,
    )
    if class_ids:
        monthly_query = monthly_query.filter(Student.class_id.in_(class_ids))
    elif _coordinator_wing():
        monthly_query = monthly_query.filter(False)
    monthly_signals = monthly_query.all()

    state_counts = {"good": 0, "okay": 0, "struggling": 0}
    for sig in monthly_signals:
        if sig.state in state_counts:
            state_counts[sig.state] += 1
    total_signals = sum(state_counts.values())

    classes_by_id = {cid: {"name": name, "section": section, "wing_id": wing_id} for cid, name, section, wing_id in class_rows}
    class_state_rollup = {}
    for sig in monthly_signals:
        if not sig.student:
            continue
        c_id = sig.student.class_id
        if c_id not in classes_by_id:
            continue
        row = class_state_rollup.setdefault(
            c_id,
            {
                "class_label": f"{classes_by_id[c_id]['name']}-{classes_by_id[c_id]['section']}",
                "good": 0,
                "okay": 0,
                "struggling": 0,
                "total": 0,
            },
        )
        if sig.state in ("good", "okay", "struggling"):
            row[sig.state] += 1
        row["total"] += 1

    class_summary = sorted(
        class_state_rollup.values(),
        key=lambda x: (x["struggling"], x["total"]),
        reverse=True,
    )

    recent_cutoff = date.today().toordinal() - 6
    recent_query = StudentStateSignal.query.join(Student, Student.id == StudentStateSignal.student_id).filter(
        StudentStateSignal.state == "struggling"
    )
    if class_ids:
        recent_query = recent_query.filter(Student.class_id.in_(class_ids))
    elif _coordinator_wing():
        recent_query = recent_query.filter(False)
    recent_rows = recent_query.order_by(StudentStateSignal.student_id, StudentStateSignal.signal_date.desc()).all()

    by_student = {}
    for row in recent_rows:
        if row.signal_date.toordinal() < recent_cutoff:
            continue
        by_student.setdefault(row.student_id, []).append(row.signal_date)

    high_risk = []
    for student_id, days in by_student.items():
        unique_days = sorted(set(days), reverse=True)
        streak = 0
        last_day = None
        for day in unique_days:
            if last_day is None:
                streak = 1
                last_day = day
                continue
            if (last_day - day).days == 1:
                streak += 1
                last_day = day
            else:
                break
        if streak >= 2:
            student = Student.query.get(student_id)
            if student and student.student_class:
                high_risk.append(
                    {
                        "student_name": student.full_name,
                        "class_label": f"{student.student_class.name}-{student.student_class.section}",
                        "streak": streak,
                    }
                )

    high_risk.sort(key=lambda x: x["streak"], reverse=True)

    return render_template(
        "admin/sss_analytics.html",
        selected_month=selected_month,
        state_counts=state_counts,
        total_signals=total_signals,
        class_summary=class_summary,
        high_risk=high_risk[:50],
    )
