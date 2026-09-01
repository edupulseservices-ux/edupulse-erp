from functools import wraps
from flask import abort, redirect, url_for, request
from flask_login import current_user


def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            user_role = (current_user.role or "").strip().lower()
            allowed_roles = [r.lower() for r in roles]
            # Principal has full executive access over admin-scoped operations.
            if user_role == "principal" and "admin" in allowed_roles:
                return fn(*args, **kwargs)
            if roles and user_role not in allowed_roles:
                # Redirect to the correct dashboard instead of a hard 403
                if user_role == "admin":
                    return redirect(url_for("admin.dashboard"))
                if user_role == "principal":
                    return redirect(url_for("dashboards.principal_dashboard"))
                if user_role == "coordinator":
                    return redirect(url_for("dashboards.coordinator_dashboard"))
                if user_role == "teacher":
                    return redirect(url_for("dashboards.teacher_dashboard"))
                if user_role == "student":
                    return redirect(url_for("dashboards.student_dashboard"))
                if user_role == "librarian":
                    return redirect(url_for("librarian.dashboard"))
                return redirect(url_for("auth.login"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator
