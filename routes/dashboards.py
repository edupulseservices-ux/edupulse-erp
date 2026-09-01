from flask import Blueprint, render_template, abort, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from flask_login import current_user
from sqlalchemy import func, case
import os
from sqlalchemy.orm import joinedload

from models.user import (
    ROLE_ADMIN,
    ROLE_PRINCIPAL,
    ROLE_COORDINATOR,
    ROLE_TEACHER,
    ROLE_STUDENT,
)
from rbac import roles_required
from models import (
    Class,
    Achievement,
    Circular,
    LeaveRequest,
    Homework,
    HomeworkSubmission,
    Result,
    AcademicYear,
    InMail,
    TeacherMessage,
    TeacherMessageReply,
    MeetingRequest,
    User,
    IdeaSubmission,
    PeerPost,
    PeerReply,
    PeerReport,
    PeerHelpfulAward,
    TopicChallenge,
    TopicChallengeSubmission,
    Competition,
    CompetitionSubmission,
    CompetitionResult,
    Student,
    StudentStateSignal,
    LibraryIssue,
    SchoolHoliday,
    PrincipalDecision,
)
from models.user import ROLE_TEACHER
from extensions import db
from datetime import date, datetime, timedelta
from calendar import monthrange
from models import AttendanceEntry, Attendance

dashboards_bp = Blueprint("dashboards", __name__)

CAREER_LIBRARY = {
    "software_engineer": {
        "title": "Software Engineer",
        "fit_tags": {"coding", "problem_solving", "math", "technology"},
        "streams": ["Science (PCM)", "Any stream with strong coding practice"],
        "roadmap": [
            "Class 9-10: Build logic in Python, math fundamentals, and one coding project every term.",
            "Class 11-12: Data structures, web basics, and competitive coding fundamentals.",
            "After school: B.Tech/BCA/BS or skill-first route with strong portfolio + internships.",
        ],
        "must_do": ["Daily coding", "GitHub portfolio", "Internships / open-source contributions"],
        "search_plan": [
            "How to become software engineer after class 12",
            "Beginner roadmap for data structures and algorithms",
            "Top student developer programs in India",
        ],
    },
    "doctor": {
        "title": "Doctor",
        "fit_tags": {"biology", "science", "healthcare", "service"},
        "streams": ["Science (PCB)"],
        "roadmap": [
            "Class 9-10: Deep biology and chemistry basics; build disciplined revision routine.",
            "Class 11-12: NEET-focused preparation with mock tests and error analysis.",
            "After school: MBBS and specialization based on clinical interest.",
        ],
        "must_do": ["NEET preparation", "Time-boxed revision", "Health science reading habit"],
        "search_plan": [
            "NEET preparation strategy for class 11 and 12",
            "MBBS path after NEET in India",
            "How to choose medical specialization",
        ],
    },
    "chartered_accountant": {
        "title": "Chartered Accountant (CA)",
        "fit_tags": {"commerce", "accounts", "finance", "analysis"},
        "streams": ["Commerce preferred (open to all with preparation)"],
        "roadmap": [
            "Class 9-10: Build arithmetic speed, accounting basics, and financial awareness.",
            "Class 11-12: Strong accounts, economics, business studies, and consistency.",
            "After school: CA Foundation -> Intermediate -> Articleship -> Final.",
        ],
        "must_do": ["Accounts mastery", "Exam calendar discipline", "Articleship planning"],
        "search_plan": [
            "CA roadmap after class 12",
            "CA Foundation preparation timetable",
            "How to get a good CA articleship",
        ],
    },
    "lawyer": {
        "title": "Lawyer",
        "fit_tags": {"debate", "writing", "social_science", "analysis"},
        "streams": ["Any stream"],
        "roadmap": [
            "Class 9-10: Reading comprehension, argument writing, and current affairs tracking.",
            "Class 11-12: Legal aptitude prep (for CLAT) + communication skills.",
            "After school: 5-year integrated law or 3-year LLB, then specialization.",
        ],
        "must_do": ["Daily newspaper analysis", "Mock legal reasoning", "Public speaking"],
        "search_plan": [
            "CLAT preparation roadmap",
            "Top legal specializations in India",
            "How to build legal research skills as a student",
        ],
    },
    "data_scientist": {
        "title": "Data Scientist / AI Specialist",
        "fit_tags": {"coding", "math", "statistics", "technology"},
        "streams": ["Science (PCM) preferred"],
        "roadmap": [
            "Class 9-10: Python + algebra + basic probability.",
            "Class 11-12: Statistics, linear algebra fundamentals, and mini ML projects.",
            "After school: Degree + strong project portfolio + internships.",
        ],
        "must_do": ["Math discipline", "Project-based learning", "Data analysis portfolio"],
        "search_plan": [
            "Data scientist roadmap for school students",
            "Beginner machine learning projects",
            "Statistics topics needed for AI careers",
        ],
    },
    "ux_designer": {
        "title": "UX/UI Designer",
        "fit_tags": {"design", "creativity", "technology", "problem_solving"},
        "streams": ["Any stream"],
        "roadmap": [
            "Class 9-10: Visual design basics, empathy mapping, and interface critique practice.",
            "Class 11-12: Figma, interaction patterns, and case-study writing.",
            "After school: Design degree/certification + strong product design portfolio.",
        ],
        "must_do": ["Design case studies", "Prototype practice", "User research basics"],
        "search_plan": [
            "UX design roadmap for beginners",
            "How to make UX portfolio in school",
            "Figma project ideas for students",
        ],
    },
    "civil_services": {
        "title": "Civil Services (IAS/IPS/IFS)",
        "fit_tags": {"social_science", "leadership", "analysis", "service"},
        "streams": ["Any stream"],
        "roadmap": [
            "Class 9-10: General awareness, writing clarity, and discipline habits.",
            "Class 11-12: NCERT depth, current affairs, and note-making practice.",
            "After school: Graduation + UPSC-focused long-term preparation.",
        ],
        "must_do": ["Current affairs notebook", "Essay writing", "Public policy reading"],
        "search_plan": [
            "UPSC roadmap from school stage",
            "Best NCERT strategy for UPSC",
            "How to improve answer writing for UPSC",
        ],
    },
    "entrepreneur": {
        "title": "Entrepreneur / Startup Founder",
        "fit_tags": {"leadership", "creativity", "business", "problem_solving"},
        "streams": ["Any stream"],
        "roadmap": [
            "Class 9-10: Identify real problems, sell small solutions, and build communication.",
            "Class 11-12: Product thinking, finance basics, and team execution.",
            "After school: Build MVPs, internships in startups, and launch iteratively.",
        ],
        "must_do": ["Problem interviews", "Basic finance", "Build and ship small products"],
        "search_plan": [
            "How to start startup as student",
            "MVP building guide for beginners",
            "Business model basics for school students",
        ],
    },
}

INTEREST_TO_TAGS = {
    "coding": {"coding", "technology", "problem_solving"},
    "biology": {"biology", "science", "healthcare"},
    "accounts": {"accounts", "finance", "commerce"},
    "debate": {"debate", "analysis", "writing"},
    "design": {"design", "creativity"},
    "leadership": {"leadership", "service", "business"},
    "math": {"math", "statistics", "analysis"},
    "social_science": {"social_science", "analysis", "service"},
}

COLLEGE_BENCHMARKS = {
    "iit_bombay": {
        "label": "IIT Bombay",
        "targets": {"academics": 92, "olympiads": 2, "leadership": 70, "portfolio": 75},
    },
    "mit": {
        "label": "MIT",
        "targets": {"academics": 95, "olympiads": 3, "leadership": 80, "portfolio": 85},
    },
    "stanford": {
        "label": "Stanford",
        "targets": {"academics": 94, "olympiads": 2, "leadership": 85, "portfolio": 90},
    },
    "oxford": {
        "label": "Oxford",
        "targets": {"academics": 95, "olympiads": 2, "leadership": 65, "portfolio": 80},
    },
    "aiims_delhi": {
        "label": "AIIMS Delhi",
        "targets": {"academics": 94, "olympiads": 1, "leadership": 55, "portfolio": 65},
    },
}

CUSTOM_COLLEGE_KEYWORDS = {
    "elite_global": ("mit", "stanford", "harvard", "princeton", "columbia", "caltech", "cambridge", "oxford"),
    "elite_india": ("iit", "aiims", "iisc", "nlud", "nlsiu", "bits", "isb"),
    "strong_national": ("nit", "iiit", "du", "jnu", "amu", "bhu", "jadavpur", "vit", "srcc"),
}

STRENGTH_TO_TAGS = {
    "problem_solving": {"problem_solving", "analysis", "math"},
    "communication": {"writing", "debate", "leadership"},
    "creativity": {"creativity", "design"},
    "consistency": {"finance", "accounts", "service"},
    "empathy": {"healthcare", "service"},
}

WORKSTYLE_TO_TAGS = {
    "people": {"service", "leadership", "healthcare"},
    "data": {"analysis", "math", "statistics", "finance"},
    "creative": {"design", "creativity", "writing"},
    "field": {"service", "leadership", "business"},
}

ASPIRATION_TO_TAGS = {
    "impact": {"service", "healthcare", "leadership"},
    "high_income": {"technology", "finance", "business"},
    "stability": {"service", "finance", "healthcare"},
    "innovation": {"technology", "creativity", "business"},
}

CONSTRAINT_PENALTIES = {
    "low_budget": {"doctor": 2},
    "early_income": {"doctor": 2, "civil_services": 1},
}

CONSTRAINT_BONUS = {
    "city_limited": {"software_engineer": 1, "data_scientist": 1, "ux_designer": 1},
}

SUBJECT_GROUP_KEYWORDS = {
    "math": ("math", "mathematics"),
    "biology": ("biology", "bio"),
    "accounts": ("account", "commerce", "economics", "business studies"),
    "social_science": ("history", "geography", "political", "civics", "social"),
    "coding": ("computer", "informatics", "ip", "it"),
    "design": ("art", "design"),
}

SUBJECT_GROUP_TO_TAGS = {
    "math": {"math", "analysis", "statistics"},
    "biology": {"biology", "science", "healthcare"},
    "accounts": {"accounts", "commerce", "finance"},
    "social_science": {"social_science", "analysis", "service"},
    "coding": {"coding", "technology", "problem_solving"},
    "design": {"design", "creativity"},
}


def _subject_group_from_name(name):
    if not name:
        return None
    value = name.lower().strip()
    for group, keys in SUBJECT_GROUP_KEYWORDS.items():
        if any(k in value for k in keys):
            return group
    return None


def _student_subject_profile(student):
    rows = db.session.query(Result).filter(Result.student_id == student.id, Result.max_marks > 0).all()
    groups = {}
    for row in rows:
        result = row
        pct = (float(result.marks_obtained) * 100.0 / float(result.max_marks)) if result.max_marks else None
        if pct is None:
            continue
        subject_name = result.subject.name if result.subject else ""
        group = _subject_group_from_name(subject_name)
        if not group:
            continue
        groups.setdefault(group, []).append(pct)
    return {k: sum(v) / len(v) for k, v in groups.items() if v}


def _career_recommendations(profile, subject_profile):
    selected_tags = set()
    reasons = []
    for key in profile.get("interests", []):
        tags = INTEREST_TO_TAGS.get(key, set())
        if tags:
            reasons.append(f"interest:{key}")
        selected_tags.update(tags)
    for key in profile.get("strengths", []):
        tags = STRENGTH_TO_TAGS.get(key, set())
        if tags:
            reasons.append(f"strength:{key}")
        selected_tags.update(tags)
    work_style = profile.get("work_style")
    if work_style:
        tags = WORKSTYLE_TO_TAGS.get(work_style, set())
        if tags:
            reasons.append(f"workstyle:{work_style}")
        selected_tags.update(tags)
    aspiration = profile.get("aspiration")
    if aspiration:
        tags = ASPIRATION_TO_TAGS.get(aspiration, set())
        if tags:
            reasons.append(f"goal:{aspiration}")
        selected_tags.update(tags)

    ranked = []
    for slug, item in CAREER_LIBRARY.items():
        score = 0.0
        matched_tags = item["fit_tags"].intersection(selected_tags)
        score += len(matched_tags) * 2.0
        why = [f"Matched {tag.replace('_', ' ')}" for tag in sorted(matched_tags)[:4]]

        for group, avg_pct in subject_profile.items():
            if group not in SUBJECT_GROUP_TO_TAGS:
                continue
            if not item["fit_tags"].intersection(SUBJECT_GROUP_TO_TAGS[group]):
                continue
            if avg_pct >= 85:
                score += 2.0
                why.append(f"Strong {group} scores")
            elif avg_pct >= 70:
                score += 1.0
                why.append(f"Good {group} base")

        for constraint in profile.get("constraints", []):
            penalty = CONSTRAINT_PENALTIES.get(constraint, {}).get(slug, 0)
            if penalty:
                score -= penalty
            bonus = CONSTRAINT_BONUS.get(constraint, {}).get(slug, 0)
            if bonus:
                score += bonus

        if score <= 0:
            continue
        confidence = max(45, min(95, int(45 + score * 8)))
        ranked.append(
            {
                "slug": slug,
                "item": item,
                "score": round(score, 1),
                "confidence": confidence,
                "why": why[:3] if why else ["General profile match"],
            }
        )
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked[:6]


def _student_admission_profile(student):
    results = Result.query.filter(Result.student_id == student.id, Result.max_marks > 0).all()
    avg_pct = 0.0
    if results:
        avg_pct = sum((float(r.marks_obtained) * 100.0 / float(r.max_marks)) for r in results) / len(results)

    achievements = Achievement.query.filter_by(student_id=student.id).all()
    olympiad_count = 0
    leadership_points = 0
    portfolio_points = 0
    for a in achievements:
        text = f"{a.title or ''} {a.event_name or ''} {a.category or ''}".lower()
        if "olympiad" in text:
            olympiad_count += 1
        if a.level and a.level.lower() in ("state", "national", "international"):
            olympiad_count += 1
            portfolio_points += 12
        elif a.level and a.level.lower() in ("school", "city"):
            portfolio_points += 8
        else:
            portfolio_points += 5
        if a.category and a.category.lower() in ("leadership", "community", "social"):
            leadership_points += 10

    approved_ideas = IdeaSubmission.query.filter_by(student_id=student.id, status="approved").count()
    helpful_awards = PeerHelpfulAward.query.filter_by(awarded_to_student_id=student.id).count()
    leadership_score = min(100, int((student.canteen_points or 0) * 0.8 + helpful_awards * 2 + approved_ideas * 10 + leadership_points))
    portfolio_score = min(100, int(portfolio_points + approved_ideas * 8 + helpful_awards * 1.5))

    return {
        "academics": round(avg_pct, 1),
        "olympiads": olympiad_count,
        "leadership": leadership_score,
        "portfolio": portfolio_score,
    }


def _simulate_admission(student, college_key):
    college = COLLEGE_BENCHMARKS.get(college_key)
    if not college:
        return None
    profile = _student_admission_profile(student)
    targets = college["targets"]

    # Weighted readiness score
    academics_ratio = min(1.2, profile["academics"] / max(1, targets["academics"]))
    olympiad_ratio = min(1.2, profile["olympiads"] / max(1, targets["olympiads"]))
    leadership_ratio = min(1.2, profile["leadership"] / max(1, targets["leadership"]))
    portfolio_ratio = min(1.2, profile["portfolio"] / max(1, targets["portfolio"]))

    readiness = (
        academics_ratio * 0.45
        + olympiad_ratio * 0.2
        + leadership_ratio * 0.15
        + portfolio_ratio * 0.2
    )
    probability = max(5, min(95, int(readiness * 100)))

    roadmap = []
    if profile["academics"] < targets["academics"]:
        gap = round(targets["academics"] - profile["academics"], 1)
        roadmap.append(f"Increase academic average by ~{gap}% with weekly test review.")
    if profile["olympiads"] < targets["olympiads"]:
        roadmap.append(f"Complete at least {targets['olympiads'] - profile['olympiads']} more Olympiad/major competition achievements.")
    if profile["leadership"] < targets["leadership"]:
        roadmap.append("Improve leadership score via club roles, peer mentoring, and social initiative projects.")
    if profile["portfolio"] < targets["portfolio"]:
        roadmap.append("Build portfolio: research/project work, documented impact, and strong statement material.")
    if not roadmap:
        roadmap.append("Maintain current performance and focus on application essays, interviews, and recommendation quality.")

    return {
        "college": college,
        "profile": profile,
        "targets": targets,
        "probability": probability,
        "roadmap": roadmap,
    }


def _build_custom_college(college_name):
    name = (college_name or "").strip()
    if not name:
        return None
    lowered = name.lower()
    targets = {"academics": 85, "olympiads": 1, "leadership": 55, "portfolio": 60}
    if any(k in lowered for k in CUSTOM_COLLEGE_KEYWORDS["elite_global"]):
        targets = {"academics": 95, "olympiads": 3, "leadership": 80, "portfolio": 88}
    elif any(k in lowered for k in CUSTOM_COLLEGE_KEYWORDS["elite_india"]):
        targets = {"academics": 93, "olympiads": 2, "leadership": 70, "portfolio": 78}
    elif any(k in lowered for k in CUSTOM_COLLEGE_KEYWORDS["strong_national"]):
        targets = {"academics": 88, "olympiads": 1, "leadership": 60, "portfolio": 68}
    return {"label": name, "targets": targets}


def _simulate_admission_custom(student, college_name):
    college = _build_custom_college(college_name)
    if not college:
        return None
    profile = _student_admission_profile(student)
    targets = college["targets"]
    academics_ratio = min(1.2, profile["academics"] / max(1, targets["academics"]))
    olympiad_ratio = min(1.2, profile["olympiads"] / max(1, targets["olympiads"]))
    leadership_ratio = min(1.2, profile["leadership"] / max(1, targets["leadership"]))
    portfolio_ratio = min(1.2, profile["portfolio"] / max(1, targets["portfolio"]))
    readiness = (
        academics_ratio * 0.45
        + olympiad_ratio * 0.2
        + leadership_ratio * 0.15
        + portfolio_ratio * 0.2
    )
    probability = max(5, min(95, int(readiness * 100)))
    roadmap = []
    if profile["academics"] < targets["academics"]:
        roadmap.append(f"Increase academic average to around {targets['academics']}% with weekly test correction.")
    if profile["olympiads"] < targets["olympiads"]:
        roadmap.append(f"Add {targets['olympiads'] - profile['olympiads']} strong competition/Olympiad achievements.")
    if profile["leadership"] < targets["leadership"]:
        roadmap.append("Take one leadership role and one peer-help/community project.")
    if profile["portfolio"] < targets["portfolio"]:
        roadmap.append("Build a stronger portfolio: projects, certifications, and documented impact.")
    if not roadmap:
        roadmap.append("Keep consistency and focus on applications, interviews, and recommendation quality.")
    return {
        "college": college,
        "profile": profile,
        "targets": targets,
        "probability": probability,
        "roadmap": roadmap,
    }


def _mentor_badge(total_helpful):
    if total_helpful >= 100:
        return "Peer Mentor Platinum"
    if total_helpful >= 50:
        return "Peer Mentor Gold"
    if total_helpful >= 20:
        return "Peer Mentor Silver"
    if total_helpful >= 5:
        return "Peer Mentor Bronze"
    return "Rising Mentor"


def _daily_streak(days_with_helpful):
    if not days_with_helpful:
        return 0
    today = date.today()
    cursor = today if today in days_with_helpful else today - timedelta(days=1)
    streak = 0
    while cursor in days_with_helpful:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


@dashboards_bp.route("/principal", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_PRINCIPAL)
def principal_dashboard():
    total_students = Student.query.count()
    total_classes_count = Class.query.count()
    total_teachers = User.query.filter(User.role == ROLE_TEACHER).count()
    pending_ideas = IdeaSubmission.query.filter_by(status="pending").count()
    pending_teacher_leaves = (
        LeaveRequest.query.join(User, LeaveRequest.requester_id == User.id)
        .filter(User.role == ROLE_TEACHER, LeaveRequest.status == "pending")
        .count()
    )
    open_peer_reports = PeerReport.query.filter(PeerReport.status != "reviewed").count()

    two_days_ago = date.today() - timedelta(days=1)
    struggling_students = (
        db.session.query(StudentStateSignal.student_id)
        .filter(
            StudentStateSignal.signal_date >= two_days_ago,
            StudentStateSignal.state == "struggling",
        )
        .distinct()
        .count()
    )
    recent_ideas = IdeaSubmission.query.order_by(IdeaSubmission.created_at.desc()).limit(5).all()
    recent_teacher_leaves = (
        LeaveRequest.query.join(User, LeaveRequest.requester_id == User.id)
        .filter(User.role == ROLE_TEACHER)
        .order_by(LeaveRequest.created_at.desc())
        .limit(5)
        .all()
    )
    month_start = date.today().replace(day=1)
    attendance_rows = (db.session.query(AttendanceEntry.status, func.count(AttendanceEntry.id)).join(Attendance, AttendanceEntry.attendance_id == Attendance.id).filter(Attendance.date >= month_start, Attendance.date <= date.today(), ~Attendance.date.in_(db.session.query(SchoolHoliday.date))).group_by(AttendanceEntry.status).all())
    attendance_map = dict(attendance_rows)
    attendance_total = sum(attendance_map.values())
    attendance_pct = round(100 * (attendance_map.get("present", 0) + attendance_map.get("late", 0)) / attendance_total) if attendance_total else 0
    attendance_breakdown = [
        {"label": label, "count": attendance_map.get(status, 0), "color": color}
        for status, label, color in [
            ("present", "Present", "#3730a3"), ("absent", "Absent", "#b91c1c"),
            ("late", "Late", "#b45309"), ("half_day", "Half-day", "#0f766e"),
            ("leave", "Leave", "#64748b"),
        ]
    ]
    attendance_max = max([item["count"] for item in attendance_breakdown] + [1])
    class_rows = (
        db.session.query(Class.name, Class.section, func.count(Student.id))
        .outerjoin(Student, Student.class_id == Class.id)
        .group_by(Class.id, Class.name, Class.section)
        .order_by(func.count(Student.id).desc()).limit(8).all()
    )
    class_overview = [{"label": f"{name}-{section}", "count": count} for name, section, count in class_rows]
    class_max = max([item["count"] for item in class_overview] + [1])

    today_value = date.today()
    heatmap_start = date(today_value.year, 1, 1)
    heatmap_end = heatmap_start + timedelta(days=364)
    heat_rows = (
        db.session.query(
            Attendance.date, func.count(AttendanceEntry.id),
            func.sum(case((AttendanceEntry.status.in_(["present", "late"]), 1), else_=0)),
        )
        .join(AttendanceEntry, AttendanceEntry.attendance_id == Attendance.id)
        .filter(Attendance.date >= heatmap_start, Attendance.date <= heatmap_end)
        .group_by(Attendance.date).all()
    )
    heat_by_date = {row_date: round((attended or 0) * 100 / total) for row_date, total, attended in heat_rows if total}
    holiday_dates = {row.date for row in SchoolHoliday.query.filter(SchoolHoliday.date >= heatmap_start, SchoolHoliday.date <= heatmap_end).all()}
    demo_heatmap = os.getenv("DEMO_HEATMAP", "").strip().lower() in {"1", "true", "yes", "on"}
    attendance_heatmap = []
    for offset in range(365):
        day = heatmap_start + timedelta(days=offset)
        percentage = heat_by_date.get(day)
        is_holiday = day in holiday_dates
        if demo_heatmap and day < today_value and percentage is None and not is_holiday:
            seed = (day.toordinal() * 1103515245 + 12345) & 0x7FFFFFFF
            if day.weekday() in (5, 6) or seed % 31 == 0:
                is_holiday = True
            else:
                percentage = 72 + seed % 29
        level = 0 if percentage is None else (1 if percentage < 75 else 2 if percentage < 85 else 3 if percentage < 95 else 4)
        attendance_heatmap.append({"date": day.isoformat(), "level": level, "percentage": percentage, "is_holiday": is_holiday, "day_number": offset + 1})

    metric_values = {
        "attendance": float(attendance_pct),
        "wellbeing": float(struggling_students),
        "pending_decisions": float(pending_ideas + pending_teacher_leaves),
    }
    if request.method == "POST" and request.form.get("action") == "add_decision":
        title = request.form.get("title", "").strip()
        metric = request.form.get("metric", "").strip()
        target_text = request.form.get("target_value", "").strip()
        if not title or metric not in metric_values:
            flash("Decision title and a valid measure are required.", "error")
        else:
            try:
                target_value = float(target_text) if target_text else None
                db.session.add(PrincipalDecision(
                    title=title, metric=metric, baseline_value=metric_values[metric],
                    target_value=target_value, notes=request.form.get("notes", "").strip() or None,
                    created_by=current_user.id,
                ))
                db.session.commit()
                flash("Decision added to the impact ledger.", "success")
            except ValueError:
                flash("Target must be a number.", "error")
        return redirect(url_for("dashboards.principal_dashboard"))

    activity_cutoff = datetime.utcnow() - timedelta(days=60)
    invisible_students = (
        Student.query.filter(
            Student.status == "active",
            ~db.session.query(Achievement.id).filter(Achievement.student_id == Student.id, Achievement.created_at >= activity_cutoff).exists(),
            ~db.session.query(Result.id).filter(Result.student_id == Student.id, Result.created_at >= activity_cutoff).exists(),
            ~db.session.query(PeerPost.id).filter(PeerPost.student_id == Student.id, PeerPost.created_at >= activity_cutoff).exists(),
            ~db.session.query(IdeaSubmission.id).filter(IdeaSubmission.student_id == Student.id, IdeaSubmission.created_at >= activity_cutoff).exists(),
        ).order_by(Student.full_name).limit(8).all()
    )

    opportunity_rows = (
        db.session.query(
            Class.id, Class.name, Class.section,
            func.count(func.distinct(Student.id)),
            func.count(func.distinct(Achievement.id)),
            func.count(func.distinct(CompetitionSubmission.id)),
        )
        .outerjoin(Student, Student.class_id == Class.id)
        .outerjoin(Achievement, Achievement.student_id == Student.id)
        .outerjoin(CompetitionSubmission, CompetitionSubmission.student_id == Student.id)
        .group_by(Class.id, Class.name, Class.section).all()
    )
    opportunity_map = []
    for class_id, name, section, student_count, achievement_count, competition_count in opportunity_rows:
        total_opportunities = achievement_count + competition_count
        rate = round(total_opportunities / student_count, 2) if student_count else 0
        opportunity_map.append({"class_id": class_id, "label": f"{name}-{section}", "students": student_count, "opportunities": total_opportunities, "rate": rate})
    opportunity_map = sorted(opportunity_map, key=lambda item: (item["rate"], -item["students"]))[:8]
    opportunity_max = max([item["rate"] for item in opportunity_map] + [1])

    passport_rows = (
        db.session.query(
            Student.id, Student.full_name, Student.class_id,
            func.count(func.distinct(Result.id)).label("results"),
            func.count(func.distinct(Achievement.id)).label("achievements"),
        )
        .outerjoin(Result, Result.student_id == Student.id)
        .outerjoin(Achievement, Achievement.student_id == Student.id)
        .filter(Student.status == "active")
        .group_by(Student.id, Student.full_name, Student.class_id)
        .order_by((func.count(func.distinct(Result.id)) + func.count(func.distinct(Achievement.id))).desc())
        .limit(6).all()
    )
    growth_passports = []
    for student_id, full_name, class_id, result_count, achievement_count in passport_rows:
        student_class = db.session.get(Class, class_id)
        readiness = min(100, result_count * 8 + achievement_count * 12)
        growth_passports.append({"id": student_id, "name": full_name, "class_name": f"{student_class.name}-{student_class.section}" if student_class else "-", "score": readiness, "results": result_count, "achievements": achievement_count})

    decisions = PrincipalDecision.query.order_by(PrincipalDecision.started_on.desc(), PrincipalDecision.id.desc()).limit(6).all()
    decision_ledger = [{"row": row, "current": metric_values.get(row.metric, row.baseline_value), "change": round(metric_values.get(row.metric, row.baseline_value) - row.baseline_value, 1), "age": (date.today() - row.started_on).days} for row in decisions]
    morning_brief = [
        {"label": "Decisions waiting", "value": pending_ideas + pending_teacher_leaves, "href": "/principal/approvals"},
        {"label": "Wellbeing check-ins", "value": struggling_students, "href": "/admin/sss-analytics"},
        {"label": "Open peer reports", "value": open_peer_reports, "href": "/admin/peer-reports"},
        {"label": "Students with no recent evidence", "value": len(invisible_students), "href": "#invisible-radar"},
    ]
    return render_template(
        "dashboards/principal.html",
        total_students=total_students,
        total_teachers=total_teachers,
        pending_ideas=pending_ideas,
        pending_teacher_leaves=pending_teacher_leaves,
        open_peer_reports=open_peer_reports,
        struggling_students=struggling_students,
        recent_ideas=recent_ideas,
        recent_teacher_leaves=recent_teacher_leaves,
        attendance_pct=attendance_pct,
        attendance_breakdown=attendance_breakdown,
        attendance_max=attendance_max,
        class_overview=class_overview,
        class_max=class_max,
        attendance_heatmap=attendance_heatmap,
        morning_brief=morning_brief,
        invisible_students=invisible_students,
        opportunity_map=opportunity_map,
        opportunity_max=opportunity_max,
        growth_passports=growth_passports,
        decision_ledger=decision_ledger,
        digital_twin={"students": total_students, "teachers": total_teachers, "classes": total_classes_count, "average_class_size": round(total_students / total_classes_count, 1) if total_classes_count else 0},
    )


@dashboards_bp.route("/principal/approvals", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_PRINCIPAL)
def principal_approvals():
    if request.method == "POST":
        action_type = request.form.get("type", "").strip()
        action = request.form.get("action", "").strip()
        if action_type == "idea":
            idea_id = request.form.get("idea_id", type=int)
            idea = IdeaSubmission.query.get_or_404(idea_id)
            if action in ("approve", "reject", "needs_changes"):
                idea.status = action if action != "approve" else "approved"
                idea.reviewed_by = current_user.id
                idea.review_notes = request.form.get("review_notes", "").strip() or None
                db.session.commit()
        elif action_type == "teacher_leave":
            leave_id = request.form.get("leave_id", type=int)
            leave = LeaveRequest.query.get_or_404(leave_id)
            requester = leave.requester
            if requester and requester.role == ROLE_TEACHER and action in ("approve", "reject"):
                leave.status = "approved" if action == "approve" else "rejected"
                leave.reviewed_by = current_user.id
                db.session.commit()
        return redirect(url_for("dashboards.principal_approvals"))

    pending_ideas = IdeaSubmission.query.filter_by(status="pending").order_by(IdeaSubmission.created_at.desc()).all()
    teacher_leaves = (
        LeaveRequest.query.join(User, LeaveRequest.requester_id == User.id)
        .filter(User.role == ROLE_TEACHER, LeaveRequest.status == "pending")
        .order_by(LeaveRequest.created_at.desc())
        .all()
    )
    return render_template(
        "dashboards/principal_approvals.html",
        pending_ideas=pending_ideas,
        teacher_leaves=teacher_leaves,
    )


@dashboards_bp.route("/principal/analytics")
@login_required
@roles_required(ROLE_PRINCIPAL)
def principal_analytics():
    today = date.today()
    month_start = today.replace(day=1)
    attendance_rows = (
        db.session.query(AttendanceEntry.status, func.count(AttendanceEntry.id))
        .join(Attendance, AttendanceEntry.attendance_id == Attendance.id)
        .filter(Attendance.date >= month_start, Attendance.date <= today)
        .group_by(AttendanceEntry.status)
        .all()
    )
    attendance_map = {status: count for status, count in attendance_rows}
    total_attendance_entries = sum(attendance_map.values())
    present_entries = attendance_map.get("present", 0)
    attendance_pct = round((present_entries / total_attendance_entries) * 100, 1) if total_attendance_entries else 0

    active_students = Student.query.filter_by(status="active").count()
    alumni_count = Student.query.filter_by(is_alumni=True).count()
    active_competitions = Competition.query.filter(Competition.status != "results_published").count()
    published_competitions = Competition.query.filter_by(status="results_published").count()

    sss_rows = (
        db.session.query(StudentStateSignal.state, func.count(StudentStateSignal.id))
        .filter(StudentStateSignal.signal_date >= month_start, StudentStateSignal.signal_date <= today)
        .group_by(StudentStateSignal.state)
        .all()
    )
    sss_map = {state: count for state, count in sss_rows}

    return render_template(
        "dashboards/principal_analytics.html",
        attendance_pct=attendance_pct,
        attendance_map=attendance_map,
        active_students=active_students,
        alumni_count=alumni_count,
        active_competitions=active_competitions,
        published_competitions=published_competitions,
        sss_map=sss_map,
    )


@dashboards_bp.route("/principal/announcements", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_PRINCIPAL)
def principal_announcements():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        body = request.form.get("body", "").strip()
        if not subject or not body:
            flash("Subject and message are required.", "error")
        else:
            msg = InMail(subject=subject, body=body, created_by=current_user.id)
            db.session.add(msg)
            db.session.commit()
            flash("Announcement published school-wide.", "success")
            return redirect(url_for("dashboards.principal_announcements"))
    items = InMail.query.order_by(InMail.created_at.desc()).limit(50).all()
    return render_template("dashboards/principal_announcements.html", items=items)


@dashboards_bp.route("/coordinator")
@login_required
@roles_required(ROLE_COORDINATOR)
def coordinator_dashboard():
    return render_template("dashboards/coordinator.html")


@dashboards_bp.route("/teacher")
@login_required
@roles_required(ROLE_TEACHER)
def teacher_dashboard():
    return render_template("dashboards/teacher.html")


@dashboards_bp.route("/student")
@login_required
@roles_required(ROLE_STUDENT)
def student_dashboard():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    today = date.today()
    year = today.year
    month = today.month
    _, days_in_month = monthrange(year, month)
    month_start = date(year, month, 1)
    month_end = date(year, month, days_in_month)

    month_total = (
        db.session.query(func.count(AttendanceEntry.id))
        .join(Attendance, AttendanceEntry.attendance_id == Attendance.id)
        .filter(
            AttendanceEntry.student_id == student.id,
            Attendance.date >= month_start,
            Attendance.date <= month_end,
            ~Attendance.date.in_(db.session.query(SchoolHoliday.date)),
        )
        .scalar()
        or 0
    )
    month_present = (
        db.session.query(func.count(AttendanceEntry.id))
        .join(Attendance, AttendanceEntry.attendance_id == Attendance.id)
        .filter(
            AttendanceEntry.student_id == student.id,
            Attendance.date >= month_start,
            Attendance.date <= month_end,
            ~Attendance.date.in_(db.session.query(SchoolHoliday.date)),
            AttendanceEntry.status == "present",
        )
        .scalar()
        or 0
    )
    month_pct = int((month_present / month_total) * 100) if month_total else 0

    ay_start = student.academic_year.start_date
    ay_end = student.academic_year.end_date
    year_total = (
        db.session.query(func.count(AttendanceEntry.id))
        .join(Attendance, AttendanceEntry.attendance_id == Attendance.id)
        .filter(
            AttendanceEntry.student_id == student.id,
            Attendance.date >= ay_start,
            Attendance.date <= ay_end,
            ~Attendance.date.in_(db.session.query(SchoolHoliday.date)),
        )
        .scalar()
        or 0
    )
    year_present = (
        db.session.query(func.count(AttendanceEntry.id))
        .join(Attendance, AttendanceEntry.attendance_id == Attendance.id)
        .filter(
            AttendanceEntry.student_id == student.id,
            Attendance.date >= ay_start,
            Attendance.date <= ay_end,
            ~Attendance.date.in_(db.session.query(SchoolHoliday.date)),
            AttendanceEntry.status == "present",
        )
        .scalar()
        or 0
    )
    year_pct = int((year_present / year_total) * 100) if year_total else 0

    portfolio_results = Result.query.filter_by(student_id=student.id).all()
    portfolio_achievements = Achievement.query.filter_by(student_id=student.id).all()
    valid_result_percentages = [
        (row.marks_obtained / row.max_marks) * 100
        for row in portfolio_results
        if row.max_marks and row.max_marks > 0
    ]
    average_result = (
        sum(valid_result_percentages) / len(valid_result_percentages)
        if valid_result_percentages
        else 0
    )
    academic_score = round(min(50, average_result * 0.5))

    level_points = {
        "school": 2,
        "inter-school": 3,
        "district": 4,
        "state": 6,
        "national": 8,
        "international": 10,
    }
    achievement_score = min(
        30,
        sum(level_points.get((item.level or "").strip().lower(), 3) for item in portfolio_achievements),
    )
    subject_breadth_score = min(10, len({row.subject_id for row in portfolio_results}) * 2)
    proof_score = (
        round(
            sum(1 for item in portfolio_achievements if item.proof_path)
            * 10
            / len(portfolio_achievements)
        )
        if portfolio_achievements
        else 0
    )
    evidence_score = subject_breadth_score + proof_score
    portfolio_score = min(100, academic_score + achievement_score + evidence_score)
    if portfolio_score >= 90:
        portfolio_label = "Exceptional"
    elif portfolio_score >= 75:
        portfolio_label = "Excellent"
    elif portfolio_score >= 60:
        portfolio_label = "Strong"
    elif portfolio_score >= 40:
        portfolio_label = "Developing"
    else:
        portfolio_label = "Building"

    return render_template(
        "student/dashboard.html",
        student=student,
        attendance_pct=month_pct,
        attendance_year_pct=year_pct,
        month=month,
        year=year,
        portfolio_rating={
            "score": portfolio_score,
            "label": portfolio_label,
            "academic": academic_score,
            "achievements": achievement_score,
            "evidence": evidence_score,
            "result_count": len(portfolio_results),
            "achievement_count": len(portfolio_achievements),
        },
    )


@dashboards_bp.route("/student/account", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_account():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action == "change_password":
            current_password = request.form.get("current_password", "").strip()
            new_password = request.form.get("new_password", "").strip()
            confirm_password = request.form.get("confirm_password", "").strip()
            if not current_password or not new_password or not confirm_password:
                flash("All password fields are required.", "error")
                return redirect(url_for("dashboards.student_account"))
            if not current_user.check_password(current_password):
                flash("Current password is incorrect.", "error")
                return redirect(url_for("dashboards.student_account"))
            if len(new_password) < 8:
                flash("New password must be at least 8 characters.", "error")
                return redirect(url_for("dashboards.student_account"))
            if new_password != confirm_password:
                flash("New password and confirm password do not match.", "error")
                return redirect(url_for("dashboards.student_account"))
            current_user.set_password(new_password)
            db.session.commit()
            flash("Password changed successfully.", "success")
            return redirect(url_for("dashboards.student_account"))

        photo = request.files.get("photo")
        if not photo or not photo.filename:
            flash("Select an image first.", "error")
            return redirect(url_for("dashboards.student_account"))
        from routes.admin import save_upload

        photo_path = save_upload(photo, "students")
        if not photo_path:
            flash("Could not upload image.", "error")
            return redirect(url_for("dashboards.student_account"))
        student.photo_path = photo_path
        db.session.commit()
        flash("Profile photo updated.", "success")
        return redirect(url_for("dashboards.student_account"))
    return render_template("student/account.html", student=student)


@dashboards_bp.route("/student/state-signal/today", methods=["GET"])
@login_required
@roles_required(ROLE_STUDENT)
def student_state_signal_today():
    student = current_user.student_profile
    if not student:
        return jsonify({"ok": False, "reason": "pending_profile"}), 200
    today = date.today()
    signal = StudentStateSignal.query.filter_by(student_id=student.id, signal_date=today).first()
    if not signal:
        return jsonify({"ok": True, "submitted": False}), 200
    return jsonify(
        {
            "ok": True,
            "submitted": True,
            "state": signal.state,
            "want_to_talk": bool(signal.want_to_talk),
        }
    ), 200


@dashboards_bp.route("/student/state-signal/checkin", methods=["POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_state_signal_checkin():
    student = current_user.student_profile
    if not student:
        return jsonify({"ok": False, "error": "pending_profile"}), 400
    payload = request.get_json(silent=True) if request.is_json else {}
    state = request.form.get("state")
    if state is None:
        state = payload.get("state")
    want_to_talk = request.form.get("want_to_talk")
    if want_to_talk is None:
        want_to_talk = payload.get("want_to_talk")
    state = (state or "").strip().lower()
    if state not in ("good", "okay", "struggling"):
        return jsonify({"ok": False, "error": "invalid_state"}), 400
    want_to_talk_bool = str(want_to_talk).lower() in ("1", "true", "yes", "on")

    today = date.today()
    signal = StudentStateSignal.query.filter_by(student_id=student.id, signal_date=today).first()
    if not signal:
        signal = StudentStateSignal(
            student_id=student.id,
            signal_date=today,
            state=state,
            want_to_talk=want_to_talk_bool,
        )
        db.session.add(signal)
    else:
        signal.state = state
        signal.want_to_talk = want_to_talk_bool
    db.session.commit()
    return jsonify({"ok": True, "submitted": True}), 200


@dashboards_bp.route("/student/achievements", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_achievements():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        level = request.form.get("level", "").strip()
        event_name = request.form.get("event_name", "").strip()
        organizer = request.form.get("organizer", "").strip()
        event_date = request.form.get("event_date")
        position = request.form.get("position", "").strip()
        score = request.form.get("score", "").strip()
        proof = request.files.get("proof")
        if not title or not category or not level or not event_date:
            flash("Title, category, level and date are required.", "error")
            return redirect(url_for("dashboards.student_achievements"))
        proof_path = None
        if proof and proof.filename:
            from routes.admin import save_upload
            proof_path = save_upload(proof, "achievements")
        achievement = Achievement(
            student_id=student.id,
            class_id=student.class_id,
            created_by=current_user.id,
            title=title,
            category=category,
            level=level,
            event_name=event_name or None,
            organizer=organizer or None,
            event_date=datetime.strptime(event_date, "%Y-%m-%d").date(),
            position=position or None,
            score=score or None,
            proof_path=proof_path,
        )
        db.session.add(achievement)
        db.session.commit()
        flash("Achievement uploaded successfully.", "success")
        return redirect(url_for("dashboards.student_achievements"))
    items = Achievement.query.filter_by(student_id=student.id).order_by(Achievement.event_date.desc()).all()
    return render_template("student/achievements.html", student=student, items=items)


@dashboards_bp.route("/student/achievements/report/<int:achievement_id>")
@login_required
@roles_required(ROLE_STUDENT)
def student_achievement_report(achievement_id):
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    achievement = Achievement.query.get_or_404(achievement_id)
    if achievement.student_id != student.id:
        abort(403)
    return render_template("student/achievement_report.html", student=student, achievement=achievement)


@dashboards_bp.route("/student/portfolio")
@login_required
@roles_required(ROLE_STUDENT)
def student_portfolio():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    achievements = Achievement.query.filter_by(student_id=student.id).order_by(Achievement.event_date.desc()).all()
    results = Result.query.filter_by(student_id=student.id).order_by(Result.created_at.desc()).all()
    return render_template(
        "student/portfolio.html",
        student=student,
        achievements=achievements,
        results=results,
    )


@dashboards_bp.route("/student/cv")
@login_required
@roles_required(ROLE_STUDENT)
def student_cv():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    achievements = Achievement.query.filter_by(student_id=student.id).order_by(Achievement.event_date.desc()).limit(20).all()
    results = Result.query.filter_by(student_id=student.id).order_by(Result.created_at.desc()).limit(20).all()
    valid_percentages = [
        (item.marks_obtained / item.max_marks) * 100
        for item in results
        if item.max_marks and item.max_marks > 0
    ]
    average = (
        round(sum(valid_percentages) / len(valid_percentages), 1)
        if valid_percentages
        else None
    )
    return render_template(
        "student/cv.html",
        student=student,
        achievements=achievements,
        results=results,
        cv_stats={
            "average": average,
            "result_count": len(results),
            "subject_count": len({item.subject_id for item in results}),
            "achievement_count": len(achievements),
        },
    )


@dashboards_bp.route("/student/attendance")
@login_required
@roles_required(ROLE_STUDENT)
def student_attendance():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    today = date.today()
    year = int(request.args.get("year", today.year))
    month = int(request.args.get("month", today.month))
    _, days_in_month = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    entries = AttendanceEntry.query.join(Attendance, AttendanceEntry.attendance_id == Attendance.id).filter(
        AttendanceEntry.student_id == student.id,
        Attendance.date >= start_date,
        Attendance.date <= end_date,
        ~Attendance.date.in_(db.session.query(SchoolHoliday.date)),
    ).all()
    status_by_date = {e.attendance.date: e.status for e in entries}
    school_holidays = {row.date for row in SchoolHoliday.query.filter(SchoolHoliday.date >= start_date, SchoolHoliday.date <= end_date).all()}

    days = []
    for d in range(1, days_in_month + 1):
        day = date(year, month, d)
        status = status_by_date.get(day)
        if day.weekday() in (5, 6) or day in school_holidays:
            status = "holiday"
        days.append({"date": day, "status": status or "no_record"})

    total_present = sum(1 for x in status_by_date.values() if x == "present")
    total_absent = sum(1 for x in status_by_date.values() if x == "absent")
    total_late = sum(1 for x in status_by_date.values() if x == "late")
    total_half = sum(1 for x in status_by_date.values() if x == "half_day")
    total_leave = sum(1 for x in status_by_date.values() if x == "leave")
    total_holiday = sum(1 for item in days if item["status"] == "holiday")
    total_no_record = sum(1 for item in days if item["status"] == "no_record")
    chart_items = [
        {"label": "Present", "count": total_present, "color": "#16a34a"},
        {"label": "Absent", "count": total_absent, "color": "#ef4444"},
        {"label": "Late", "count": total_late, "color": "#f59e0b"},
        {"label": "Half-day", "count": total_half, "color": "#8b5cf6"},
        {"label": "Leave", "count": total_leave, "color": "#06b6d4"},
        {"label": "Holiday", "count": total_holiday, "color": "#64748b"},
        {"label": "No record", "count": total_no_record, "color": "#e2e8f0"},
    ]
    gradient_parts = []
    cumulative = 0
    for item in chart_items:
        start = (cumulative / days_in_month) * 360
        cumulative += item["count"]
        end = (cumulative / days_in_month) * 360
        if item["count"]:
            gradient_parts.append(f'{item["color"]} {start:.2f}deg {end:.2f}deg')

    return render_template(
        "student/attendance.html",
        student=student,
        days=days,
        year=year,
        month=month,
        total_present=total_present,
        total_absent=total_absent,
        total_late=total_late,
        total_half=total_half,
        total_leave=total_leave,
        chart_items=chart_items,
        chart_gradient=", ".join(gradient_parts),
        chart_total=days_in_month,
        month_label=start_date.strftime("%B %Y"),
    )


@dashboards_bp.route("/student/leave", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_leave():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        leave_type = request.form.get("leave_type", "").strip()
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")
        reason = request.form.get("reason", "").strip()
        if not leave_type or not start_date or not end_date:
            abort(400)
        leave = LeaveRequest(
            requester_id=current_user.id,
            leave_type=leave_type,
            start_date=datetime.strptime(start_date, "%Y-%m-%d").date(),
            end_date=datetime.strptime(end_date, "%Y-%m-%d").date(),
            reason=reason or None,
            status="pending",
        )
        db.session.add(leave)
        db.session.commit()
    items = LeaveRequest.query.filter_by(requester_id=current_user.id).order_by(
        LeaveRequest.created_at.desc()
    ).all()
    return render_template("student/leave.html", student=student, items=items)


@dashboards_bp.route("/student/circulars")
@login_required
@roles_required(ROLE_STUDENT)
def student_circulars():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    wing_id = student.student_class.wing_id if student.student_class else None
    items = []
    if wing_id:
        items = Circular.query.filter(
            (Circular.wing_id == wing_id) | (Circular.wing_id.is_(None))
        ).order_by(Circular.created_at.desc()).limit(50).all()
    return render_template("student/circulars.html", student=student, items=items)


@dashboards_bp.route("/student/homework", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_homework():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")

    if request.method == "POST":
        homework_id = request.form.get("homework_id", type=int)
        text_answer = request.form.get("text_answer", "").strip()
        file = request.files.get("file")
        homework = Homework.query.get_or_404(homework_id)
        if homework.class_id != student.class_id:
            abort(403)
        submission = HomeworkSubmission.query.filter_by(
            homework_id=homework.id, student_id=student.id
        ).first()
        if submission and submission.status == "graded":
            abort(403)
        file_path = None
        file_name = None
        if file and file.filename:
            from routes.admin import save_upload
            file_path = save_upload(file, "homework_submissions")
            file_name = file.filename
        if not text_answer and not file_path:
            abort(400)
        if not submission:
            submission = HomeworkSubmission(
                homework_id=homework.id,
                student_id=student.id,
            )
            db.session.add(submission)
        submission.text_answer = text_answer or None
        submission.file_path = file_path or submission.file_path
        submission.file_name = file_name or submission.file_name
        submission.submitted_at = datetime.utcnow()
        if homework.due_date and submission.submitted_at.date() > homework.due_date:
            submission.is_late = True
        submission.status = "submitted" if not submission.status else submission.status
        db.session.commit()

    items = Homework.query.filter_by(class_id=student.class_id).order_by(Homework.created_at.desc()).limit(50).all()
    submissions = HomeworkSubmission.query.filter_by(student_id=student.id).all()
    submission_map = {s.homework_id: s for s in submissions}
    return render_template(
        "student/homework.html",
        student=student,
        items=items,
        submission_map=submission_map,
    )


@dashboards_bp.route("/student/library")
@login_required
@roles_required(ROLE_STUDENT)
def student_library():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    today = date.today()
    items = (
        LibraryIssue.query.filter_by(student_id=student.id)
        .order_by(LibraryIssue.created_at.desc())
        .limit(200)
        .all()
    )
    meta = {}
    for issue in items:
        overdue_days = 0
        if issue.status != "returned" and issue.due_on and issue.due_on < today:
            overdue_days = (today - issue.due_on).days
        meta[issue.id] = {"overdue_days": overdue_days}
    return render_template("student/library.html", student=student, items=items, meta=meta)


@dashboards_bp.route("/student/results")
@login_required
@roles_required(ROLE_STUDENT)
def student_results():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    year_id = request.args.get("year_id", type=int)
    exam = request.args.get("exam", "").strip()
    query = Result.query.filter_by(student_id=student.id)
    if year_id:
        query = query.filter_by(academic_year_id=year_id)
    if exam:
        query = query.filter(Result.exam_name.ilike(f"%{exam}%"))
    items = query.order_by(Result.created_at.desc()).all()
    years = AcademicYear.query.order_by(AcademicYear.start_date.desc()).all()
    return render_template(
        "student/results.html",
        student=student,
        items=items,
        years=years,
        selected_year_id=year_id,
        exam=exam,
    )


@dashboards_bp.route("/student/inmail")
@login_required
@roles_required(ROLE_STUDENT)
def student_inmail():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    items = InMail.query.order_by(InMail.created_at.desc()).limit(200).all()
    return render_template("student/inmail.html", student=student, items=items)


@dashboards_bp.route("/student/messages", methods=["GET"])
@login_required
@roles_required(ROLE_STUDENT)
def student_messages():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    items = TeacherMessage.query.filter(
        (TeacherMessage.target_type == "class") & (TeacherMessage.class_id == student.class_id)
        | ((TeacherMessage.target_type == "student") & (TeacherMessage.student_id == student.id))
    ).order_by(TeacherMessage.created_at.desc()).limit(200).all()
    return render_template("student/messages.html", student=student, items=items)


@dashboards_bp.route("/student/messages/<int:message_id>", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_message_thread(message_id):
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    msg = TeacherMessage.query.get_or_404(message_id)
    allowed = (
        (msg.target_type == "class" and msg.class_id == student.class_id)
        or (msg.target_type == "student" and msg.student_id == student.id)
    )
    if not allowed:
        abort(403)
    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if not body:
            abort(400)
        reply = TeacherMessageReply(
            message_id=msg.id,
            sender_role="student",
            sender_id=student.id,
            body=body,
        )
        db.session.add(reply)
        db.session.commit()
        return redirect(url_for("dashboards.student_message_thread", message_id=msg.id))
    replies = TeacherMessageReply.query.filter_by(message_id=msg.id).order_by(TeacherMessageReply.created_at.asc()).all()
    return render_template("student/message_thread.html", student=student, msg=msg, replies=replies)


@dashboards_bp.route("/student/meetings", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_meetings():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        teacher_id = request.form.get("teacher_id", type=int)
        requested_date = request.form.get("requested_date")
        reason = request.form.get("reason", "").strip()
        if not teacher_id or not requested_date:
            abort(400)
        req_date = datetime.strptime(requested_date, "%Y-%m-%d").date()
        if req_date.weekday() in (5, 6):
            abort(400)
        meeting = MeetingRequest(
            student_id=student.id,
            teacher_id=teacher_id,
            requested_date=req_date,
            reason=reason or None,
            status="pending",
        )
        db.session.add(meeting)
        db.session.commit()
    teachers = User.query.filter(User.role == ROLE_TEACHER).order_by(User.full_name).all()
    items = MeetingRequest.query.filter_by(student_id=student.id).order_by(MeetingRequest.created_at.desc()).all()
    return render_template("student/meetings.html", student=student, teachers=teachers, items=items)


@dashboards_bp.route("/student/ideas", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_ideas():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        attachment = request.files.get("attachment")
        attachment_path = None
        if attachment and attachment.filename:
            from routes.admin import save_upload
            attachment_path = save_upload(attachment, "ideas")
        if not title or not category or not description:
            abort(400)
        idea = IdeaSubmission(
            student_id=student.id,
            title=title,
            category=category,
            description=description,
            attachment_path=attachment_path,
            status="pending",
        )
        db.session.add(idea)
        db.session.commit()
    items = IdeaSubmission.query.filter_by(student_id=student.id).order_by(IdeaSubmission.created_at.desc()).all()
    return render_template("student/ideas.html", student=student, items=items)


@dashboards_bp.route("/student/career-counseling", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_career_counseling():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")

    form_state = {
        "interests": [],
        "strengths": [],
        "work_style": "",
        "aspiration": "",
        "constraints": [],
    }
    recommendations = []
    subject_profile = _student_subject_profile(student)
    if request.method == "POST":
        form_state["interests"] = request.form.getlist("interests")
        form_state["strengths"] = request.form.getlist("strengths")
        form_state["work_style"] = request.form.get("work_style", "").strip()
        form_state["aspiration"] = request.form.get("aspiration", "").strip()
        form_state["constraints"] = request.form.getlist("constraints")

        if len(form_state["interests"]) < 2:
            flash("Select at least 2 interests for accurate recommendations.", "error")
        elif len(form_state["strengths"]) < 1:
            flash("Select at least 1 strength.", "error")
        elif not form_state["work_style"] or not form_state["aspiration"]:
            flash("Select work style and aspiration.", "error")
        else:
            recommendations = _career_recommendations(form_state, subject_profile)

    return render_template(
        "student/career_counseling.html",
        student=student,
        form_state=form_state,
        recommendations=recommendations,
        subject_profile=subject_profile,
    )


@dashboards_bp.route("/student/career-counseling/<string:career_slug>", methods=["GET"])
@login_required
@roles_required(ROLE_STUDENT)
def student_career_roadmap(career_slug):
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    career = CAREER_LIBRARY.get(career_slug)
    if not career:
        abort(404)
    return render_template(
        "student/career_roadmap.html",
        student=student,
        career=career,
        career_slug=career_slug,
    )


@dashboards_bp.route("/student/college-simulator", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_college_simulator():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    selected_college = "mit"
    custom_college_name = ""
    simulation = None
    if request.method == "POST":
        custom_college_name = request.form.get("dream_college_name", "").strip()
        selected_college = request.form.get("dream_college", "mit").strip()
        if custom_college_name:
            simulation = _simulate_admission_custom(student, custom_college_name)
        else:
            simulation = _simulate_admission(student, selected_college)
    return render_template(
        "student/college_simulator.html",
        student=student,
        colleges=COLLEGE_BENCHMARKS,
        selected_college=selected_college,
        custom_college_name=custom_college_name,
        simulation=simulation,
    )


@dashboards_bp.route("/student/competitions", methods=["GET"])
@login_required
@roles_required(ROLE_STUDENT)
def student_competitions():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    def _class_number(name):
        if not name:
            return None
        if name.isdigit():
            return int(name)
        name_lower = name.lower()
        if name_lower in ("kg", "prep"):
            return 0
        return None

    class_number = _class_number(student.student_class.name) if student.student_class else None
    query = Competition.query
    if class_number is not None:
        query = query.filter(
            (Competition.eligibility_min.is_(None) | (Competition.eligibility_min <= class_number))
            & (Competition.eligibility_max.is_(None) | (Competition.eligibility_max >= class_number))
        )
    items = query.order_by(Competition.start_date.desc()).all()
    return render_template("student/competitions.html", student=student, items=items)


@dashboards_bp.route("/student/competitions/<int:competition_id>", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_competition_detail(competition_id):
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    comp = Competition.query.get_or_404(competition_id)
    if request.method == "POST":
        text_entry = request.form.get("text_entry", "").strip()
        link = request.form.get("link", "").strip()
        file = request.files.get("file")
        file_path = None
        if file and file.filename:
            from routes.admin import save_upload
            file_path = save_upload(file, "competitions")
        submission = CompetitionSubmission.query.filter_by(
            competition_id=comp.id, student_id=student.id
        ).first()
        if not submission:
            submission = CompetitionSubmission(
                competition_id=comp.id,
                student_id=student.id,
            )
            db.session.add(submission)
        submission.text_entry = text_entry or None
        submission.link = link or None
        submission.file_path = file_path or submission.file_path
        db.session.commit()
        return redirect(url_for("dashboards.student_competition_detail", competition_id=comp.id))
    submission = CompetitionSubmission.query.filter_by(
        competition_id=comp.id, student_id=student.id
    ).first()
    results = CompetitionResult.query.filter_by(competition_id=comp.id, student_id=student.id).all()
    achievement_report_id = None
    if results:
        achievement = Achievement.query.filter_by(
            student_id=student.id,
            title=comp.title,
            event_name=comp.title,
            event_date=comp.end_date,
        ).first()
        if not achievement:
            result = results[0]
            achievement = Achievement(
                student_id=student.id,
                class_id=student.class_id,
                title=comp.title,
                category=comp.category or "Competition",
                level="School",
                event_name=comp.title,
                organizer="EduPulse Competition",
                event_date=comp.end_date,
                position=result.position,
                score=None,
                created_by=comp.announced_by or comp.created_by,
            )
            db.session.add(achievement)
            db.session.commit()
        achievement_report_id = achievement.id
    public_results = []
    if comp.status == "results_published":
        public_results = CompetitionResult.query.filter_by(competition_id=comp.id).all()
    return render_template(
        "student/competition_detail.html",
        student=student,
        comp=comp,
        submission=submission,
        results=results,
        achievement_report_id=achievement_report_id,
        public_results=public_results,
    )


@dashboards_bp.route("/student/peer-hub", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_peer_hub():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action == "submit_challenge":
            challenge_id = request.form.get("challenge_id", type=int)
            answer = request.form.get("answer", "").strip()
            challenge = TopicChallenge.query.get_or_404(challenge_id)
            allowed_class_ids = {student.class_id}
            if student.student_class:
                sibling_classes = Class.query.filter(
                    Class.name == student.student_class.name,
                    Class.section == student.student_class.section,
                ).all()
                for cls in sibling_classes:
                    allowed_class_ids.add(cls.id)
            if challenge.class_id not in allowed_class_ids:
                abort(403)
            if not answer:
                abort(400)
            submission = TopicChallengeSubmission.query.filter_by(
                challenge_id=challenge.id,
                student_id=student.id,
            ).first()
            if not submission:
                submission = TopicChallengeSubmission(
                    challenge_id=challenge.id,
                    student_id=student.id,
                    answer=answer,
                )
                db.session.add(submission)
            else:
                submission.answer = answer
            db.session.commit()
            return redirect(url_for("dashboards.student_peer_hub"))
    posts = (
        PeerPost.query.options(joinedload(PeerPost.student))
        .filter_by(status="active")
        .order_by(PeerPost.created_at.desc())
        .limit(60)
        .all()
    )
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)

    week_start_dt = datetime.combine(week_start, datetime.min.time())
    month_start_dt = datetime.combine(month_start, datetime.min.time())

    weekly_rows = (
        db.session.query(
            PeerHelpfulAward.awarded_to_student_id,
            func.count(PeerHelpfulAward.id).label("points"),
        )
        .filter(PeerHelpfulAward.created_at >= week_start_dt)
        .group_by(PeerHelpfulAward.awarded_to_student_id)
        .order_by(func.count(PeerHelpfulAward.id).desc())
        .limit(10)
        .all()
    )
    monthly_rows = (
        db.session.query(
            PeerHelpfulAward.awarded_to_student_id,
            func.count(PeerHelpfulAward.id).label("points"),
        )
        .filter(PeerHelpfulAward.created_at >= month_start_dt)
        .group_by(PeerHelpfulAward.awarded_to_student_id)
        .order_by(func.count(PeerHelpfulAward.id).desc())
        .limit(10)
        .all()
    )
    student_ids = {r[0] for r in weekly_rows} | {r[0] for r in monthly_rows}
    students_by_id = {}
    if student_ids:
        students_by_id = {s.id: s for s in Student.query.filter(Student.id.in_(student_ids)).all()}
    totals_by_student = {}
    if student_ids:
        totals_rows = (
            db.session.query(
                PeerHelpfulAward.awarded_to_student_id,
                func.count(PeerHelpfulAward.id),
            )
            .filter(PeerHelpfulAward.awarded_to_student_id.in_(student_ids))
            .group_by(PeerHelpfulAward.awarded_to_student_id)
            .all()
        )
        totals_by_student = {student_id: total for student_id, total in totals_rows}
    weekly_leaderboard = [
        {
            "student": students_by_id.get(student_id),
            "points": points,
            "badge": _mentor_badge(totals_by_student.get(student_id, 0)),
        }
        for student_id, points in weekly_rows
        if students_by_id.get(student_id)
    ]
    monthly_leaderboard = [
        {
            "student": students_by_id.get(student_id),
            "points": points,
            "badge": _mentor_badge(totals_by_student.get(student_id, 0)),
        }
        for student_id, points in monthly_rows
        if students_by_id.get(student_id)
    ]

    total_helpful = (
        db.session.query(func.count(PeerHelpfulAward.id))
        .filter(PeerHelpfulAward.awarded_to_student_id == student.id)
        .scalar()
        or 0
    )
    recent_awards = (
        db.session.query(PeerHelpfulAward.created_at)
        .filter(PeerHelpfulAward.awarded_to_student_id == student.id)
        .order_by(PeerHelpfulAward.created_at.desc())
        .limit(400)
        .all()
    )
    helpful_days = {dt.date() for (dt,) in recent_awards if dt}
    class_ids_for_challenge = [student.class_id]
    if student.student_class:
        sibling_classes = Class.query.filter(
            Class.name == student.student_class.name,
            Class.section == student.student_class.section,
        ).all()
        for cls in sibling_classes:
            if cls.id not in class_ids_for_challenge:
                class_ids_for_challenge.append(cls.id)

    challenge_query = TopicChallenge.query.filter(
        TopicChallenge.status == "active",
        TopicChallenge.class_id.in_(class_ids_for_challenge),
    )
    challenge = challenge_query.filter(
        TopicChallenge.week_start <= today,
        TopicChallenge.week_end >= today,
    ).order_by(TopicChallenge.week_start.desc()).first()
    if not challenge:
        # fallback: show nearest active challenge for this class/section across academic-year duplicates
        challenge = challenge_query.order_by(TopicChallenge.week_start.desc()).first()
    challenge_submission = None
    if challenge:
        challenge_submission = TopicChallengeSubmission.query.filter_by(
            challenge_id=challenge.id,
            student_id=student.id,
        ).first()

    return render_template(
        "student/peer_hub.html",
        student=student,
        posts=posts,
        weekly_leaderboard=weekly_leaderboard,
        monthly_leaderboard=monthly_leaderboard,
        helpful_total=total_helpful,
        helpful_streak=_daily_streak(helpful_days),
        mentor_badge=_mentor_badge(total_helpful),
        challenge=challenge,
        challenge_submission=challenge_submission,
    )


@dashboards_bp.route("/student/peer-hub/new", methods=["GET", "POST"], strict_slashes=False)
@login_required
@roles_required(ROLE_STUDENT)
def student_peer_new():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        attachment = request.files.get("attachment")
        attachment_path = None
        if attachment and attachment.filename:
            attachment.seek(0, 2)
            attachment_size = attachment.tell()
            attachment.seek(0)
            if attachment_size > 5 * 1024 * 1024:
                flash("Attachment must be 5 MB or smaller.", "error")
                return render_template("student/peer_new.html", student=student)
            from routes.admin import save_upload
            attachment_path = save_upload(attachment, "peer_posts")
        if not title or not category or not description:
            abort(400)
        post = PeerPost(
            student_id=student.id,
            title=title,
            category=category,
            description=description,
            attachment_path=attachment_path,
            status="active",
        )
        db.session.add(post)
        db.session.commit()
        return redirect(url_for("dashboards.student_peer_hub"))
    return render_template("student/peer_new.html", student=student)


@dashboards_bp.route("/student/peer-hub/<int:post_id>", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_peer_thread(post_id):
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    post = PeerPost.query.get_or_404(post_id)
    if post.status != "active":
        abort(403)
    if request.method == "POST":
        body = request.form.get("body", "").strip()
        if not body:
            abort(400)
        reply = PeerReply(
            post_id=post.id,
            student_id=student.id,
            body=body,
            status="active",
        )
        db.session.add(reply)
        db.session.commit()
        return redirect(url_for("dashboards.student_peer_thread", post_id=post.id))
    replies = (
        PeerReply.query.options(joinedload(PeerReply.student))
        .filter_by(post_id=post.id, status="active")
        .order_by(PeerReply.created_at.asc())
        .all()
    )
    awarded_reply_ids = set()
    if post.student_id == student.id:
        awarded_reply_ids = {
            reply_id
            for (reply_id,) in db.session.query(PeerHelpfulAward.reply_id).filter(
                PeerHelpfulAward.awarded_by_student_id == student.id,
                PeerHelpfulAward.post_id == post.id,
            ).all()
        }
    return render_template(
        "student/peer_thread.html",
        student=student,
        post=post,
        replies=replies,
        awarded_reply_ids=awarded_reply_ids,
    )


@dashboards_bp.route("/student/peer-hub/<int:post_id>/helpful", methods=["POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_peer_helpful(post_id):
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    post = PeerPost.query.get_or_404(post_id)
    if post.student_id != student.id:
        abort(403)
    reply_id = request.form.get("reply_id", type=int)
    reply = PeerReply.query.get_or_404(reply_id)
    if reply.post_id != post.id:
        abort(403)
    if reply.student_id == student.id:
        abort(403)
    existing = PeerHelpfulAward.query.filter_by(
        awarded_by_student_id=student.id,
        reply_id=reply.id,
    ).first()
    if existing:
        return redirect(url_for("dashboards.student_peer_thread", post_id=post.id))
    # award 1 point to reply author
    reply_author = reply.student
    if reply_author:
        reply_author.canteen_points = (reply_author.canteen_points or 0) + 1
        db.session.add(
            PeerHelpfulAward(
                post_id=post.id,
                reply_id=reply.id,
                awarded_by_student_id=student.id,
                awarded_to_student_id=reply_author.id,
            )
        )
        db.session.commit()
    return redirect(url_for("dashboards.student_peer_thread", post_id=post.id))


@dashboards_bp.route("/student/peer-hub/report", methods=["POST"])
@login_required
@roles_required(ROLE_STUDENT)
def student_peer_report():
    student = current_user.student_profile
    if not student:
        return render_template("student/pending_profile.html")
    target_type = request.form.get("target_type")
    target_id = request.form.get("target_id", type=int)
    reason = request.form.get("reason", "").strip()
    details = request.form.get("details", "").strip()
    if target_type not in ("post", "reply") or not target_id or not reason:
        abort(400)
    report = PeerReport(
        reporter_id=student.id,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
        details=details or None,
        status="open",
    )
    db.session.add(report)
    db.session.commit()
    return redirect(request.referrer or url_for("dashboards.student_peer_hub"))
