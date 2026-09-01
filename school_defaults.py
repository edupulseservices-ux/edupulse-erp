from datetime import date

from extensions import db
from models import Wing, AcademicYear, Class


CLASS_ORDER = [
    ("KG", "Primary"),
    ("Prep", "Primary"),
    ("1", "Junior"),
    ("2", "Junior"),
    ("3", "Junior"),
    ("4", "Junior"),
    ("5", "Junior"),
    ("6", "Middle"),
    ("7", "Middle"),
    ("8", "Middle"),
    ("9", "Senior"),
    ("10", "Senior"),
    ("11", "Senior"),
    ("12", "Senior"),
]
SECTIONS = ["A", "B", "C", "D", "E", "F", "G", "H"]


def _academic_year_for_today(today):
    # Default school year: June 1 -> May 31
    if today.month >= 6:
        start_year = today.year
    else:
        start_year = today.year - 1
    end_year = start_year + 1
    name = f"{start_year}-{end_year}"
    start_date = date(start_year, 6, 1)
    end_date = date(end_year, 5, 31)
    return name, start_date, end_date


def ensure_academic_years():
    today = date.today()
    current = AcademicYear.query.filter_by(is_current=True).first()
    if not current:
        name, start_date, end_date = _academic_year_for_today(today)
        current = AcademicYear.query.filter_by(name=name).first()
        if not current:
            current = AcademicYear(
                name=name,
                start_date=start_date,
                end_date=end_date,
                is_current=True,
            )
            db.session.add(current)
            db.session.flush()
        else:
            current.is_current = True

    next_year_name = f"{int(current.name.split('-')[0]) + 1}-{int(current.name.split('-')[1]) + 1}"
    next_year = AcademicYear.query.filter_by(name=next_year_name).first()
    if not next_year:
        start_year = int(current.name.split("-")[1])
        start_date = date(start_year, 6, 1)
        end_date = date(start_year + 1, 5, 31)
        next_year = AcademicYear(
            name=next_year_name,
            start_date=start_date,
            end_date=end_date,
            is_current=False,
        )
        db.session.add(next_year)
    db.session.commit()
    return current, next_year


def ensure_wings():
    wings = ["Primary", "Junior", "Middle", "Senior"]
    wing_map = {}
    for name in wings:
        wing = Wing.query.filter_by(name=name).first()
        if not wing:
            wing = Wing(name=name)
            db.session.add(wing)
        wing_map[name] = wing
    db.session.commit()
    return wing_map


def ensure_classes_for_year(academic_year_id):
    wing_map = ensure_wings()
    for order, (class_name, wing_name) in enumerate(CLASS_ORDER):
        wing = wing_map[wing_name]
        for section in SECTIONS:
            existing = Class.query.filter_by(
                name=class_name,
                section=section,
                wing_id=wing.id,
                academic_year_id=academic_year_id,
            ).first()
            if not existing:
                db.session.add(
                    Class(
                        name=class_name,
                        section=section,
                        grade_level=order,
                        wing_id=wing.id,
                        academic_year_id=academic_year_id,
                    )
                )
    db.session.commit()


def ensure_defaults():
    current, next_year = ensure_academic_years()
    ensure_classes_for_year(current.id)
    if next_year:
        ensure_classes_for_year(next_year.id)
    return current, next_year


def get_current_year():
    current = AcademicYear.query.filter_by(is_current=True).first()
    if current:
        return current
    return AcademicYear.query.order_by(AcademicYear.start_date.desc()).first()
