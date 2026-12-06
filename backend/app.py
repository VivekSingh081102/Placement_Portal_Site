import os
from flask import Flask, send_from_directory
from celery import Celery
from config import Config
from extensions import db, jwt, cache, mail

celery = Celery(__name__)


def create_app():
    app = Flask(__name__, static_folder="../frontend/static", template_folder="../frontend/templates")
    app.config.from_object(Config)

    # Ensure dirs
    os.makedirs(app.config.get("UPLOAD_FOLDER", "uploads"), exist_ok=True)
    os.makedirs(app.config.get("EXPORT_FOLDER", "exports"), exist_ok=True)

    # Init extensions
    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)

    # Cache – fallback to simple if Redis unavailable
    try:
        cache.init_app(app)
        with app.app_context():
            cache.get("_test")
    except Exception:
        app.config["CACHE_TYPE"] = "SimpleCache"
        cache.init_app(app)

    # Celery
    celery.conf.update(
        broker_url=app.config["CELERY_BROKER_URL"],
        result_backend=app.config["CELERY_RESULT_BACKEND"],
        beat_schedule={
            "daily-reminders": {
                "task": "send_daily_reminders",
                "schedule": 86400.0,  # every 24h
            },
            "monthly-report": {
                "task": "generate_monthly_report",
                "schedule": 2592000.0,  # ~30 days
            },
        },
        timezone="UTC",
    )

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask

    # Import celery tasks
    import jobs.export_csv
    import jobs.daily_reminder
    import jobs.monthly_report

    # Register blueprints
    from api.auth import auth_bp
    from api.admin import admin_bp
    from api.company import company_bp
    from api.student import student_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(company_bp, url_prefix="/api/company")
    app.register_blueprint(student_bp, url_prefix="/api/student")

    # Serve Vue SPA
    @app.route("/")
    def index():
        return send_from_directory(app.template_folder, "index.html")

    # Serve uploaded resumes
    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    # Catch-all: serve SPA for any non-API, non-static route
    @app.route("/<path:path>")
    def catch_all(path):
        if path.startswith("api/") or path.startswith("static/"):
            return "", 404
        return send_from_directory(app.template_folder, "index.html")

    # Create tables & seed admin
    with app.app_context():
        db.create_all()
        from seed import seed_admin
        seed_admin()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
