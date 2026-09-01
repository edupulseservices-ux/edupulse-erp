from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify, abort
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os

from extensions import db
from models import (
    Class,
    Wing,
    Subject,
    Student,
    AcademicYear,
    Attendance,
    AttendanceEntry,
    Homework,
    HomeworkSubmission,
    Result,
    LeaveRequest,
    Circular,
    Achievement,
    InMail,
    TeacherMessage,
    TeacherMessageReply,
    MeetingRequest,
    Competition,
    CompetitionSubmission,
    CompetitionResult,
    StudentStateSignal,
    SchoolHoliday,
)
from models import User
from flask import Response
from models.user import ROLE_TEACHER, ROLE_STUDENT
from rbac import roles_required

teacher_bp = Blueprint("teacher", __name__, url_prefix="/teacher")


def save_upload(file_storage, subdir):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], subdir)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename)
    file_storage.save(path)
    return path.replace("\\", "/")


@teacher_bp.route("/", methods=["GET"])
@login_required
@roles_required(ROLE_TEACHER)
def dashboard():
    return render_template("dashboards/teacher.html")


@teacher_bp.route("/state-signal/alerts", methods=["GET"])
@login_required
@roles_required(ROLE_TEACHER)
def state_signal_alerts():
    today = date.today()
    lookback_start = today - timedelta(days=7)
    rows = (
        StudentStateSignal.query.join(Student, Student.id == StudentStateSignal.student_id)
        .filter(StudentStateSignal.signal_date >= lookback_start)
        .order_by(StudentStateSignal.student_id, StudentStateSignal.signal_date.desc())
        .all()
    )

    by_student = {}
    for row in rows:
        by_student.setdefault(row.student_id, []).append(row)

    alerts = []
    for student_id, signals in by_student.items():
        signals_sorted = sorted(signals, key=lambda x: x.signal_date, reverse=True)
        streak = 0
        last_date = None
        for sig in signals_sorted:
            if sig.state != "struggling":
                break
            if last_date is None:
                if (today - sig.signal_date).days > 2:
                    break
                streak = 1
                last_date = sig.signal_date
                continue
            if (last_date - sig.signal_date).days == 1:
                streak += 1
                last_date = sig.signal_date
            else:
                break
        if streak < 2:
            continue
        student = Student.query.get(student_id)
        if not student or not student.student_class:
            continue
        alerts.append(
            {
                "student_id": student.id,
                "student_name": student.full_name,
                "class_name": student.student_class.name,
                "section": student.student_class.section,
                "streak_days": streak,
            }
        )

    alerts.sort(key=lambda x: x["streak_days"], reverse=True)
    return jsonify({"ok": True, "alerts": alerts[:20]}), 200


@teacher_bp.route("/attendance", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def attendance():
    current_year = AcademicYear.query.filter_by(is_current=True).first()
    classes_query = Class.query
    if current_year:
        classes_query = classes_query.filter(Class.academic_year_id == current_year.id)
    classes = classes_query.order_by(Class.name, Class.section).all()
    selected_class_id = request.values.get("class_id", type=int)
    allowed_class_ids = {row.id for row in classes}
    if selected_class_id and selected_class_id not in allowed_class_ids and current_year:
        stale_class = db.session.get(Class, selected_class_id)
        if stale_class:
            current_match = Class.query.filter_by(
                name=stale_class.name,
                section=stale_class.section,
                academic_year_id=current_year.id,
            ).first()
            selected_class_id = current_match.id if current_match else None
    selected_date = request.values.get("date")
    if not selected_date:
        selected_date = datetime.today().strftime("%Y-%m-%d")
    selected_date_obj = datetime.strptime(selected_date, "%Y-%m-%d").date()
    today = datetime.today().date()
    holiday = SchoolHoliday.query.filter_by(date=selected_date_obj).first()

    if selected_date_obj == today and not holiday:
        for daily_class in classes:
            active_students = Student.query.filter_by(class_id=daily_class.id, status="active").all()
            if not active_students:
                continue
            attendance_row = Attendance.query.filter_by(class_id=daily_class.id, date=today).first()
            if not attendance_row:
                attendance_row = Attendance(class_id=daily_class.id, date=today, created_by=current_user.id)
                db.session.add(attendance_row)
                db.session.flush()
            existing_ids = {row.student_id for row in AttendanceEntry.query.filter_by(attendance_id=attendance_row.id).all()}
            for student in active_students:
                if student.id not in existing_ids:
                    db.session.add(AttendanceEntry(attendance_id=attendance_row.id, student_id=student.id, status="absent"))
        db.session.commit()

    students = []
    if selected_class_id:
        students = (
            Student.query.filter_by(class_id=selected_class_id, status="active")
            .order_by(Student.full_name)
            .all()
        )

    if request.method == "POST":
        class_id = request.form.get("class_id", type=int)
        date_str = request.form.get("date")
        date_obj = datetime.strptime(date_str, "%Y-%m-%d").date() if date_str else None
        if request.form.get("action") == "holiday":
            if date_obj != today:
                flash("Teachers can mark only today as a holiday.", "error")
            elif not SchoolHoliday.query.filter_by(date=date_obj).first():
                db.session.add(SchoolHoliday(date=date_obj, title="School holiday", marked_by=current_user.id))
                db.session.commit()
                flash("Today is now a school holiday. Attendance is disabled and ignored for every class.", "success")
            return redirect(url_for("teacher.attendance", class_id=class_id, date=date_str))
        if not class_id or not date_obj:
            flash("Class and date are required.", "error")
        else:
            if date_obj != today:
                flash("Teachers can edit attendance only for today.", "error")
                return redirect(url_for("teacher.attendance", class_id=class_id, date=date_str))
            if SchoolHoliday.query.filter_by(date=date_obj).first():
                flash("Attendance cannot be recorded on a school holiday.", "error")
                return redirect(url_for("teacher.attendance", class_id=class_id, date=date_str))
            attendance_row = Attendance.query.filter_by(class_id=class_id, date=date_obj).first()
            if not attendance_row:
                attendance_row = Attendance(
                    class_id=class_id, date=date_obj, created_by=current_user.id
                )
                db.session.add(attendance_row)
                db.session.flush()
            else:
                AttendanceEntry.query.filter_by(attendance_id=attendance_row.id).delete()

            students = Student.query.filter_by(class_id=class_id, status="active").all()
            for student in students:
                status = request.form.get(f"status_{student.id}", "absent")
                entry = AttendanceEntry(
                    attendance_id=attendance_row.id,
                    student_id=student.id,
                    status=status,
                )
                db.session.add(entry)
            db.session.commit()
            flash("Attendance saved.", "success")
            return redirect(url_for("teacher.attendance", class_id=class_id, date=date_str))
    status_map = {}
    if selected_class_id:
        selected_row = Attendance.query.filter_by(class_id=selected_class_id, date=selected_date_obj).first()
        if selected_row:
            status_map = {entry.student_id: entry.status for entry in selected_row.entries}
    recent = Attendance.query.order_by(Attendance.date.desc()).limit(20).all()
    return render_template(
        "teacher/attendance.html",
        classes=classes,
        recent=recent,
        selected_class_id=selected_class_id,
        selected_date=selected_date,
        students=students,
        status_map=status_map,
        holiday=holiday,
        today=today,
    )


@teacher_bp.route("/attendance/export")
@login_required
@roles_required(ROLE_TEACHER)
def attendance_export():
    class_id = request.args.get("class_id", type=int)
    date_str = request.args.get("date")
    if not class_id or not date_str:
        flash("Select class and date to export.", "error")
        return redirect(url_for("teacher.attendance"))
    date_obj = datetime.strptime(date_str, "%Y-%m-%d").date()
    attendance_row = Attendance.query.filter_by(class_id=class_id, date=date_obj).first()
    if not attendance_row:
        flash("No attendance found for selected class/date.", "error")
        return redirect(url_for("teacher.attendance", class_id=class_id, date=date_str))
    entries = AttendanceEntry.query.filter_by(attendance_id=attendance_row.id).all()
    rows = ["student_name,status"]
    for e in entries:
        rows.append(f"{e.student.full_name},{e.status}")
    csv_data = "\n".join(rows)
    filename = f"attendance_{attendance_row.attendance_class.name}-{attendance_row.attendance_class.section}_{date_str}.csv"
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@teacher_bp.route("/homework", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def homework():
    classes = Class.query.order_by(Class.academic_year_id.desc(), Class.name, Class.section).all()
    subjects = Subject.query.order_by(Subject.name).all()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        class_id = request.form.get("class_id")
        subject_id = request.form.get("subject_id")
        due_date = request.form.get("due_date")
        attachment_path = save_upload(request.files.get("attachment"), "homework")
        attachment_name = None
        if request.files.get("attachment") and request.files.get("attachment").filename:
            attachment_name = request.files.get("attachment").filename
        if not title or not class_id or not subject_id:
            flash("Title, class, and subject are required.", "error")
        else:
            hw = Homework(
                title=title,
                description=description or None,
                class_id=class_id,
                subject_id=subject_id,
                due_date=datetime.strptime(due_date, "%Y-%m-%d").date()
                if due_date
                else None,
                attachment_path=attachment_path,
                attachment_name=attachment_name,
                created_by=current_user.id,
            )
            db.session.add(hw)
            db.session.commit()
            flash("Homework assigned.", "success")
            return redirect(url_for("teacher.homework"))
    items = Homework.query.order_by(Homework.created_at.desc()).limit(30).all()
    return render_template("teacher/homework.html", classes=classes, subjects=subjects, items=items)


@teacher_bp.route("/homework/<int:homework_id>/submissions", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def homework_submissions(homework_id):
    homework = Homework.query.get_or_404(homework_id)
    if request.method == "POST":
        submission_id = request.form.get("submission_id", type=int)
        grade = request.form.get("grade", "").strip()
        remarks = request.form.get("remarks", "").strip()
        submission = HomeworkSubmission.query.get_or_404(submission_id)
        if submission.homework_id != homework.id:
            abort(403)
        submission.grade = grade or None
        submission.remarks = remarks or None
        submission.status = "graded"
        submission.graded_by = current_user.id
        submission.graded_at = datetime.utcnow()
        db.session.commit()
        flash("Submission graded.", "success")
        return redirect(url_for("teacher.homework_submissions", homework_id=homework.id))

    submissions = HomeworkSubmission.query.filter_by(homework_id=homework.id).order_by(
        HomeworkSubmission.submitted_at.desc()
    ).all()
    return render_template(
        "teacher/homework_submissions.html",
        homework=homework,
        submissions=submissions,
    )


@teacher_bp.route("/results", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def results():
    classes = Class.query.order_by(Class.academic_year_id.desc(), Class.name, Class.section).all()
    subjects = Subject.query.order_by(Subject.name).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    if request.method == "POST":
        student_id = request.form.get("student_id")
        subject_id = request.form.get("subject_id")
        academic_year_id = request.form.get("academic_year_id")
        exam_name = request.form.get("exam_name", "").strip()
        marks_obtained = request.form.get("marks_obtained")
        max_marks = request.form.get("max_marks")
        grade = request.form.get("grade", "").strip()
        remarks = request.form.get("remarks", "").strip()
        if not student_id or not subject_id or not academic_year_id or not exam_name:
            flash("Student, subject, year, and exam name are required.", "error")
        else:
            result = Result(
                student_id=student_id,
                subject_id=subject_id,
                academic_year_id=academic_year_id,
                exam_name=exam_name,
                marks_obtained=float(marks_obtained or 0),
                max_marks=float(max_marks or 0),
                grade=grade or None,
                remarks=remarks or None,
                created_by=current_user.id,
                updated_by=current_user.id,
            )
            db.session.add(result)
            db.session.commit()
            flash("Result saved.", "success")
            return redirect(url_for("teacher.results"))
    items = Result.query.order_by(Result.created_at.desc()).limit(30).all()
    return render_template("teacher/results.html", classes=classes, subjects=subjects, years=years, items=items)


@teacher_bp.route("/results/<int:result_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def results_edit(result_id):
    result = Result.query.get_or_404(result_id)
    classes = Class.query.order_by(Class.academic_year_id.desc(), Class.name, Class.section).all()
    subjects = Subject.query.order_by(Subject.name).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    if request.method == "POST":
        student_id = request.form.get("student_id")
        subject_id = request.form.get("subject_id")
        academic_year_id = request.form.get("academic_year_id")
        exam_name = request.form.get("exam_name", "").strip()
        marks_obtained = request.form.get("marks_obtained")
        max_marks = request.form.get("max_marks")
        grade = request.form.get("grade", "").strip()
        remarks = request.form.get("remarks", "").strip()
        if not student_id or not subject_id or not academic_year_id or not exam_name:
            flash("Student, subject, year, and exam name are required.", "error")
        else:
            result.student_id = student_id
            result.subject_id = subject_id
            result.academic_year_id = academic_year_id
            result.exam_name = exam_name
            result.marks_obtained = float(marks_obtained or 0)
            result.max_marks = float(max_marks or 0)
            result.grade = grade or None
            result.remarks = remarks or None
            result.updated_by = current_user.id
            result.updated_at = datetime.utcnow()
            db.session.commit()
            flash("Result updated.", "success")
            return redirect(url_for("teacher.results"))
    students = Student.query.filter_by(class_id=result.student.student_class.id).order_by(Student.full_name).all()
    return render_template(
        "teacher/results_edit.html",
        result=result,
        classes=classes,
        subjects=subjects,
        years=years,
        students=students,
    )


@teacher_bp.route("/results/<int:result_id>/delete", methods=["POST"])
@login_required
@roles_required(ROLE_TEACHER)
def results_delete(result_id):
    result = Result.query.get_or_404(result_id)
    db.session.delete(result)
    db.session.commit()
    flash("Result deleted.", "success")
    return redirect(url_for("teacher.results"))


@teacher_bp.route("/leave", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def leave_requests():
    if request.method == "POST":
        leave_type = request.form.get("leave_type", "").strip()
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        reason = request.form.get("reason", "").strip()
        if not leave_type or not start_date or not end_date:
            flash("Leave type and dates are required.", "error")
        else:
            leave = LeaveRequest(
                requester_id=current_user.id,
                leave_type=leave_type,
                start_date=datetime.strptime(start_date, "%Y-%m-%d").date(),
                end_date=datetime.strptime(end_date, "%Y-%m-%d").date(),
                reason=reason or None,
            )
            db.session.add(leave)
            db.session.commit()
            flash("Leave request submitted.", "success")
            return redirect(url_for("teacher.leave_requests"))
    items = LeaveRequest.query.filter_by(requester_id=current_user.id).order_by(
        LeaveRequest.created_at.desc()
    ).all()
    return render_template("teacher/leave.html", items=items)


@teacher_bp.route("/leave-approvals", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def leave_approvals():
    if request.method == "POST":
        leave_id = request.form.get("leave_id", type=int)
        action = request.form.get("action")
        leave = LeaveRequest.query.get_or_404(leave_id)
        requester = leave.requester
        if requester.role != ROLE_STUDENT:
            abort(403)
        if action == "approve":
            leave.status = "approved"
            leave.reviewed_by = current_user.id
        elif action == "reject":
            leave.status = "rejected"
            leave.reviewed_by = current_user.id
        db.session.commit()
        return redirect(url_for("teacher.leave_approvals"))
    items = LeaveRequest.query.join(User, LeaveRequest.requester_id == User.id).filter(
        User.role == ROLE_STUDENT
    ).order_by(LeaveRequest.created_at.desc()).limit(100).all()
    return render_template("teacher/leave_approvals.html", items=items)


@teacher_bp.route("/circulars", methods=["GET"])
@login_required
@roles_required(ROLE_TEACHER)
def circulars():
    # Teachers can see all circulars regardless of wing
    items = Circular.query.order_by(Circular.created_at.desc()).limit(50).all()
    return render_template("teacher/circulars.html", items=items)


@teacher_bp.route("/inmail", methods=["GET"])
@login_required
@roles_required(ROLE_TEACHER)
def inmail():
    items = InMail.query.order_by(InMail.created_at.desc()).limit(200).all()
    return render_template("teacher/inmail.html", items=items)


@teacher_bp.route("/messages", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def messages():
    classes = Class.query.order_by(Class.academic_year_id.desc(), Class.name, Class.section).all()
    if request.method == "POST":
        target_type = request.form.get("target_type")
        class_id = request.form.get("class_id", type=int)
        student_id = request.form.get("student_id", type=int)
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()
        if not subject or not body:
            flash("Subject and message are required.", "error")
        elif target_type == "class" and not class_id:
            flash("Select class and section.", "error")
        elif target_type == "student" and not student_id:
            flash("Select a student.", "error")
        else:
            msg = TeacherMessage(
                teacher_id=current_user.id,
                target_type=target_type,
                class_id=class_id if target_type == "class" else None,
                student_id=student_id if target_type == "student" else None,
                subject=subject,
                body=body,
            )
            db.session.add(msg)
            db.session.commit()
            flash("Message sent.", "success")
            return redirect(url_for("teacher.messages"))
    items = TeacherMessage.query.filter_by(teacher_id=current_user.id).order_by(TeacherMessage.created_at.desc()).limit(200).all()
    return render_template("teacher/messages.html", classes=classes, items=items)


@teacher_bp.route("/messages/<int:message_id>", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def message_thread(message_id):
    msg = TeacherMessage.query.get_or_404(message_id)
    if msg.teacher_id != current_user.id:
        abort(403)
    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if not body:
            flash("Reply cannot be empty.", "error")
        else:
            reply = TeacherMessageReply(
                message_id=msg.id,
                sender_role="teacher",
                sender_id=current_user.id,
                body=body,
            )
            db.session.add(reply)
            db.session.commit()
            return redirect(url_for("teacher.message_thread", message_id=msg.id))
    replies = TeacherMessageReply.query.filter_by(message_id=msg.id).order_by(TeacherMessageReply.created_at.asc()).all()
    return render_template("teacher/message_thread.html", msg=msg, replies=replies)


@teacher_bp.route("/meetings", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def meetings():
    if request.method == "POST":
        meeting_id = request.form.get("meeting_id", type=int)
        action = request.form.get("action")
        approved_time = request.form.get("approved_time")
        meeting = MeetingRequest.query.get_or_404(meeting_id)
        if meeting.teacher_id != current_user.id:
            abort(403)
        if action == "approve":
            if not approved_time:
                flash("Time is required to approve.", "error")
            else:
                meeting.status = "approved"
                meeting.approved_time = datetime.strptime(approved_time, "%H:%M").time()
                meeting.approved_by = current_user.id
                db.session.commit()
                flash("Meeting approved.", "success")
        elif action == "reject":
            meeting.status = "rejected"
            meeting.approved_by = current_user.id
            db.session.commit()
            flash("Meeting rejected.", "success")
        return redirect(url_for("teacher.meetings"))
    items = MeetingRequest.query.filter_by(teacher_id=current_user.id).order_by(MeetingRequest.created_at.desc()).all()
    return render_template("teacher/meetings.html", items=items)


@teacher_bp.route("/competitions", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def competitions():
    from school_defaults import get_current_year
    current_year = get_current_year()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        rules = request.form.get("rules", "").strip()
        eligibility_min = request.form.get("eligibility_min", type=int)
        eligibility_max = request.form.get("eligibility_max", type=int)
        submission_type = request.form.get("submission_type")
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        if not title or not category or not description or not submission_type or not start_date or not end_date:
            flash("Title, category, description, submission type, and dates are required.", "error")
        else:
            comp = Competition(
                title=title,
                category=category,
                description=description,
                rules=rules or None,
                eligibility_min=eligibility_min,
                eligibility_max=eligibility_max,
                submission_type=submission_type,
                start_date=datetime.strptime(start_date, "%Y-%m-%d").date(),
                end_date=datetime.strptime(end_date, "%Y-%m-%d").date(),
                status="open",
                created_by=current_user.id,
            )
            db.session.add(comp)
            db.session.commit()
            flash("Competition created.", "success")
            return redirect(url_for("teacher.competitions"))
    items = Competition.query.order_by(Competition.created_at.desc()).limit(200).all()
    return render_template("teacher/competitions.html", items=items)


@teacher_bp.route("/competitions/<int:competition_id>/submissions", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def competition_submissions(competition_id):
    comp = Competition.query.get_or_404(competition_id)
    if request.method == "POST":
        student_id = request.form.get("student_id", type=int)
        position = request.form.get("position", "").strip()
        remarks = request.form.get("remarks", "").strip()
        action = request.form.get("action")
        if action == "announce":
            comp.status = "results_published"
            comp.announced_by = current_user.id
            comp.announced_at = datetime.utcnow()
            # Create achievement entries for winners (idempotent)
            results = CompetitionResult.query.filter_by(competition_id=comp.id).all()
            for r in results:
                existing = Achievement.query.filter_by(
                    student_id=r.student_id,
                    title=comp.title,
                    event_name=comp.title,
                    event_date=comp.end_date,
                ).first()
                if existing:
                    continue
                student = Student.query.get(r.student_id)
                class_id = student.class_id if student else None
                achievement = Achievement(
                    student_id=r.student_id,
                    class_id=class_id,
                    title=comp.title,
                    category=comp.category or "Competition",
                    level="School",
                    event_name=comp.title,
                    organizer="EduPulse Competition",
                    event_date=comp.end_date,
                    position=r.position,
                    score=None,
                    created_by=current_user.id,
                )
                db.session.add(achievement)
            db.session.commit()
            return redirect(url_for("teacher.competition_submissions", competition_id=comp.id))
        if student_id and position:
            existing = CompetitionResult.query.filter_by(competition_id=comp.id, student_id=student_id).first()
            if not existing:
                existing = CompetitionResult(
                    competition_id=comp.id,
                    student_id=student_id,
                    position=position,
                    remarks=remarks or None,
                )
                db.session.add(existing)
            else:
                existing.position = position
                existing.remarks = remarks or None
            db.session.commit()
            flash("Result saved.", "success")
            return redirect(url_for("teacher.competition_submissions", competition_id=comp.id))
    submissions = CompetitionSubmission.query.filter_by(competition_id=comp.id).order_by(CompetitionSubmission.submitted_at.desc()).all()
    results = CompetitionResult.query.filter_by(competition_id=comp.id).all()
    return render_template(
        "teacher/competition_submissions.html",
        comp=comp,
        submissions=submissions,
        results=results,
    )


@teacher_bp.route("/achievements", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_TEACHER)
def achievements():
    classes = Class.query.order_by(Class.academic_year_id.desc(), Class.name, Class.section).all()
    students = Student.query.order_by(Student.full_name).all()
    if request.method == "POST":
        student_id = request.form.get("student_id")
        class_id = request.form.get("class_id")
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        level = request.form.get("level", "").strip()
        event_name = request.form.get("event_name", "").strip()
        organizer = request.form.get("organizer", "").strip()
        event_date = request.form.get("event_date")
        position = request.form.get("position", "").strip()
        score = request.form.get("score", "").strip()
        proof_path = save_upload(request.files.get("proof"), "achievements")
        if not student_id or not class_id or not title or not category or not level or not event_date:
            flash("Student, class, title, category, level, and date are required.", "error")
        else:
            achievement = Achievement(
                student_id=student_id,
                class_id=class_id,
                title=title,
                category=category,
                level=level,
                event_name=event_name or None,
                organizer=organizer or None,
                event_date=datetime.strptime(event_date, "%Y-%m-%d").date(),
                position=position or None,
                score=score or None,
                proof_path=proof_path,
                created_by=current_user.id,
            )
            db.session.add(achievement)
            db.session.commit()
            flash("Achievement added.", "success")
            return redirect(url_for("teacher.achievements"))

    q_class = request.args.get("class_id", type=int)
    q_student = request.args.get("student_id", type=int)
    q_category = request.args.get("category", "").strip()
    q_level = request.args.get("level", "").strip()
    q_from = request.args.get("from")
    q_to = request.args.get("to")

    query = Achievement.query
    if q_class:
        query = query.filter_by(class_id=q_class)
    if q_student:
        query = query.filter_by(student_id=q_student)
    if q_category:
        query = query.filter(Achievement.category.ilike(f"%{q_category}%"))
    if q_level:
        query = query.filter(Achievement.level.ilike(f"%{q_level}%"))
    if q_from:
        query = query.filter(Achievement.event_date >= datetime.strptime(q_from, "%Y-%m-%d").date())
    if q_to:
        query = query.filter(Achievement.event_date <= datetime.strptime(q_to, "%Y-%m-%d").date())
    items = query.order_by(Achievement.event_date.desc()).limit(200).all()

    return render_template(
        "teacher/achievements.html",
        classes=classes,
        students=students,
        items=items,
        q_class=q_class,
        q_student=q_student,
        q_category=q_category,
        q_level=q_level,
        q_from=q_from,
        q_to=q_to,
    )


@teacher_bp.route("/achievements/report")
@login_required
@roles_required(ROLE_TEACHER)
def achievement_report():
    student_id = request.args.get("student_id", type=int)
    student = Student.query.get_or_404(student_id)
    items = Achievement.query.filter_by(student_id=student_id).order_by(Achievement.event_date.desc()).all()
    return render_template("teacher/achievement_report.html", student=student, items=items)


@teacher_bp.route("/students")
@login_required
@roles_required(ROLE_TEACHER)
def students_by_class():
    class_id = request.args.get("class_id", type=int)
    if not class_id:
        return jsonify([])
    students = Student.query.filter_by(class_id=class_id).order_by(Student.full_name).all()
    return jsonify([{"id": s.id, "name": s.full_name} for s in students])
