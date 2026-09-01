from datetime import datetime, date

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from extensions import db
from models import LibraryBook, LibraryIssue, Student, Teacher
from models.user import ROLE_LIBRARIAN
from rbac import roles_required

librarian_bp = Blueprint("librarian", __name__, url_prefix="/librarian")


@librarian_bp.route("/")
@login_required
@roles_required(ROLE_LIBRARIAN)
def dashboard():
    total_books = LibraryBook.query.count()
    active_issues = LibraryIssue.query.filter_by(status="issued").count()
    overdue = LibraryIssue.query.filter(
        LibraryIssue.status == "issued",
        LibraryIssue.due_on < date.today(),
    ).count()
    recent = LibraryIssue.query.order_by(LibraryIssue.created_at.desc()).limit(10).all()
    return render_template(
        "librarian/dashboard.html",
        total_books=total_books,
        active_issues=active_issues,
        overdue=overdue,
        recent=recent,
    )


@librarian_bp.route("/books", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_LIBRARIAN)
def books():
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
            flash("Book added.", "success")
            return redirect(url_for("librarian.books"))
    q = request.args.get("q", "").strip()
    books_query = LibraryBook.query
    if q:
        books_query = books_query.filter(
            (LibraryBook.title.ilike(f"%{q}%"))
            | (LibraryBook.author.ilike(f"%{q}%"))
            | (LibraryBook.isbn.ilike(f"%{q}%"))
        )
    items = books_query.order_by(LibraryBook.title.asc()).limit(300).all()
    return render_template("librarian/books.html", items=items, q=q)


@librarian_bp.route("/issues", methods=["GET", "POST"])
@login_required
@roles_required(ROLE_LIBRARIAN)
def issues():
    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action == "issue":
            book_id = request.form.get("book_id", type=int)
            borrower_type = request.form.get("borrower_type", "").strip()
            borrower_id = request.form.get("borrower_id", type=int)
            due_on = request.form.get("due_on", "").strip()
            if borrower_type not in ("student", "teacher") or not borrower_id or not due_on:
                flash("Book, borrower, and due date are required.", "error")
                return redirect(url_for("librarian.issues"))
            book = LibraryBook.query.get_or_404(book_id)
            if book.available_copies <= 0:
                flash("No available copies.", "error")
                return redirect(url_for("librarian.issues"))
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
            flash("Book issued.", "success")
            return redirect(url_for("librarian.issues"))
        if action == "return":
            issue_id = request.form.get("issue_id", type=int)
            fine_amount = request.form.get("fine_amount", type=float) or 0
            issue = LibraryIssue.query.get_or_404(issue_id)
            if issue.status == "returned":
                flash("Already returned.", "error")
                return redirect(url_for("librarian.issues"))
            issue.status = "returned"
            issue.returned_on = date.today()
            issue.fine_amount = fine_amount
            if issue.book:
                issue.book.available_copies = min(issue.book.available_copies + 1, issue.book.total_copies)
            db.session.commit()
            flash("Book returned.", "success")
            return redirect(url_for("librarian.issues"))

    books = LibraryBook.query.filter_by(status="active").order_by(LibraryBook.title.asc()).all()
    students = Student.query.order_by(Student.full_name.asc()).limit(1000).all()
    teachers = Teacher.query.order_by(Teacher.full_name.asc()).limit(500).all()
    items = LibraryIssue.query.order_by(LibraryIssue.created_at.desc()).limit(300).all()
    return render_template(
        "librarian/issues.html",
        books=books,
        students=students,
        teachers=teachers,
        items=items,
    )

