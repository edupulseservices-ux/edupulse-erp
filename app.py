import os
import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, render_template, send_from_directory, request, redirect, url_for, flash, jsonify
from dotenv import load_dotenv
from werkzeug.exceptions import HTTPException

from extensions import db, login_manager, migrate

load_dotenv()


def create_app():
    app = Flask(__name__)

    secret_key = os.getenv("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY must be set in the environment")
    app.config["SECRET_KEY"] = secret_key
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = os.getenv("UPLOAD_FOLDER", "uploads")
    # Keep global exception handlers active even in development mode.
    app.config["PROPAGATE_EXCEPTIONS"] = False

    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    login_manager.login_view = "auth.login"

    # IMPORTANT: Import models AFTER db is initialized
    from models import User  # noqa: F401

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from routes.admin import admin_bp
    from routes.auth import auth_bp
    from routes.dashboards import dashboards_bp
    from routes.teacher import teacher_bp
    from routes.librarian import librarian_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(dashboards_bp)
    app.register_blueprint(teacher_bp)
    app.register_blueprint(librarian_bp)

    @app.route("/")
    def home():
        # Landing preview switch:
        # /                 -> original landing
        # /?landing=v3      -> experimental landing v3
        # /?landing=award   -> new award landing
        # /?landing=v2      -> previous three.js landing
        # /?landing=original -> old landing
        landing = request.args.get("landing", "").strip().lower()
        if landing == "v3":
            return render_template("index_v3.html")
        if landing == "award":
            return render_template("index_award.html")
        if landing == "original":
            return render_template("index.html")
        if landing == "v2":
            return render_template("index_v2.html")
        return render_template("index.html")

    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        if filename.startswith("uploads/"):
            filename = filename[len("uploads/"):]
        upload_root = app.config["UPLOAD_FOLDER"]
        return send_from_directory(upload_root, filename)

    @app.route("/service-worker.js")
    def service_worker():
        response = send_from_directory(app.static_folder, "service-worker.js")
        response.headers["Cache-Control"] = "no-cache"
        response.headers["Service-Worker-Allowed"] = "/"
        return response

    log_dir = os.path.join(app.root_path, "logs")
    os.makedirs(log_dir, exist_ok=True)
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, "errors.log"),
        maxBytes=2 * 1024 * 1024,
        backupCount=5,
    )
    file_handler.setLevel(logging.ERROR)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s [in %(pathname)s:%(lineno)d]")
    )
    if not any(isinstance(h, RotatingFileHandler) for h in app.logger.handlers):
        app.logger.addHandler(file_handler)

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("errors/500.html"), 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return error
        try:
            db.session.rollback()
        except Exception:
            pass

        app.logger.exception("Unhandled error: %s", error)

        if request.path.startswith("/student/state-signal") or request.path.startswith("/teacher/state-signal"):
            return jsonify({"ok": False, "error": "server_error"}), 500
        if request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": False, "error": "server_error"}), 500

        flash("Something went wrong. The error was logged.", "error")
        return redirect(request.referrer or url_for("home"))

    return app


app = create_app()

if __name__ == "__main__":
    debug_mode = os.getenv("DEBUG") == "True"
    app.run(
        host=os.getenv("HOST", "0.0.0.0"),
        debug=debug_mode,
        port=int(os.getenv("PORT", 5000)),
        use_reloader=debug_mode,
    )
