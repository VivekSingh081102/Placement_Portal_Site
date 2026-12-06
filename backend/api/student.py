import os
from flask import Blueprint, request, jsonify, current_app, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timezone
from extensions import db, cache
from models import User, StudentProfile, PlacementDrive, Application

student_bp = Blueprint("student", __name__)


def get_student_user():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if not user or user.role != "student":
        return None, None
    return user, user.student_profile


# ── Profile ────────────────────────────────────────────────
@student_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_profile():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    return jsonify(profile.to_dict()), 200


@student_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    data = request.get_json()
    for field in ["name", "branch", "phone", "skills"]:
        if field in data:
            setattr(profile, field, data[field])
    if "cgpa" in data:
        profile.cgpa = float(data["cgpa"])
    if "year" in data:
        profile.year = int(data["year"])
    db.session.commit()
    return jsonify({"message": "Profile updated", "profile": profile.to_dict()}), 200


# ── Resume upload ──────────────────────────────────────────
@student_bp.route("/resume", methods=["POST"])
@jwt_required()
def upload_resume():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    if "resume" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    f = request.files["resume"]
    if not f.filename:
        return jsonify({"error": "No file selected"}), 400
    upload_dir = current_app.config.get("UPLOAD_FOLDER", "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    ext = f.filename.rsplit(".", 1)[-1] if "." in f.filename else "pdf"
    filename = f"resume_{profile.id}.{ext}"
    filepath = os.path.join(upload_dir, filename)
    f.save(filepath)
    profile.resume_path = filename
    db.session.commit()
    return jsonify({"message": "Resume uploaded", "filename": filename}), 200


# ── Browse Drives ──────────────────────────────────────────
@student_bp.route("/drives", methods=["GET"])
@jwt_required()
def list_drives():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403

    search = request.args.get("search", "").strip()
    branch = request.args.get("branch", "").strip()
    min_pkg = request.args.get("min_package", None)

    @cache.cached(timeout=30, key_prefix="approved_drives")
    def get_all_approved():
        return [d.to_dict() for d in PlacementDrive.query.filter_by(status="approved")
                .order_by(PlacementDrive.created_at.desc()).all()]

    drives = get_all_approved()

    # Apply filters
    if search:
        sl = search.lower()
        drives = [d for d in drives if sl in d["title"].lower() or sl in d["company_name"].lower()]
    if branch:
        bl = branch.lower()
        drives = [d for d in drives if d["eligibility_branch"].lower() == "all" or bl in d["eligibility_branch"].lower()]
    if min_pkg:
        try:
            mp = float(min_pkg)
            drives = [d for d in drives if d["package_lpa"] >= mp]
        except ValueError:
            pass

    # Mark already-applied drives
    applied_drive_ids = {a.drive_id for a in Application.query.filter_by(student_id=profile.id).all()}
    for d in drives:
        d["already_applied"] = d["id"] in applied_drive_ids

    return jsonify(drives), 200


# ── Apply ──────────────────────────────────────────────────
@student_bp.route("/apply/<int:drive_id>", methods=["POST"])
@jwt_required()
def apply_drive(drive_id):
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    if profile.is_blacklisted:
        return jsonify({"error": "Your account has been blacklisted"}), 403

    drive = PlacementDrive.query.get(drive_id)
    if not drive:
        return jsonify({"error": "Drive not found"}), 404
    if drive.status != "approved":
        return jsonify({"error": "This drive is not open for applications"}), 400

    # Deadline check
    if drive.deadline and datetime.now(timezone.utc) > drive.deadline.replace(tzinfo=timezone.utc):
        return jsonify({"error": "Application deadline has passed"}), 400

    # Eligibility: CGPA
    if drive.min_cgpa > 0 and profile.cgpa < drive.min_cgpa:
        return jsonify({"error": f"Minimum CGPA required: {drive.min_cgpa}. Your CGPA: {profile.cgpa}"}), 400

    # Eligibility: Year
    if drive.eligibility_year and profile.year != drive.eligibility_year:
        return jsonify({"error": f"This drive is for year {drive.eligibility_year} students only"}), 400

    # Eligibility: Branch
    if drive.eligibility_branch.lower() != "all":
        allowed = [b.strip().lower() for b in drive.eligibility_branch.split(",")]
        if profile.branch.lower() not in allowed:
            return jsonify({"error": f"Your branch ({profile.branch}) is not eligible"}), 400

    # Duplicate check
    existing = Application.query.filter_by(student_id=profile.id, drive_id=drive_id).first()
    if existing:
        return jsonify({"error": "You have already applied to this drive"}), 409

    app = Application(student_id=profile.id, drive_id=drive_id)
    db.session.add(app)
    db.session.commit()
    cache.delete("admin_dashboard")
    return jsonify({"message": "Applied successfully", "application": app.to_dict()}), 201


# ── My Applications ───────────────────────────────────────
@student_bp.route("/applications", methods=["GET"])
@jwt_required()
def my_applications():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    apps = Application.query.filter_by(student_id=profile.id).order_by(Application.applied_at.desc()).all()
    return jsonify([a.to_dict() for a in apps]), 200


# ── Dashboard ─────────────────────────────────────────────
@student_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    apps = Application.query.filter_by(student_id=profile.id).all()
    return jsonify({
        "profile": profile.to_dict(),
        "total_applications": len(apps),
        "shortlisted": sum(1 for a in apps if a.status == "shortlisted"),
        "selected": sum(1 for a in apps if a.status == "selected"),
        "rejected": sum(1 for a in apps if a.status == "rejected"),
        "pending": sum(1 for a in apps if a.status == "applied"),
    }), 200


# ── Export CSV (async via celery or sync fallback) ─────────
@student_bp.route("/export", methods=["POST"])
@jwt_required()
def export_csv():
    user, profile = get_student_user()
    if not user:
        return jsonify({"error": "Student access required"}), 403
    try:
        from jobs.export_csv import export_applications_csv
        task = export_applications_csv.delay(profile.id)
        return jsonify({"message": "Export started. You'll be notified when ready.", "task_id": task.id}), 202
    except Exception:
        # Fallback: sync export
        import csv, io
        apps = Application.query.filter_by(student_id=profile.id).all()
        export_dir = current_app.config.get("EXPORT_FOLDER", "exports")
        os.makedirs(export_dir, exist_ok=True)
        filepath = os.path.join(export_dir, f"applications_{profile.id}.csv")
        with open(filepath, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Student ID", "Company Name", "Drive Title", "Application Status", "Applied Date"])
            for a in apps:
                writer.writerow([
                    profile.roll_no,
                    a.drive.company.name if a.drive and a.drive.company else "",
                    a.drive.title if a.drive else "",
                    a.status,
                    a.applied_at.strftime("%Y-%m-%d") if a.applied_at else "",
                ])
        return jsonify({"message": "Export ready", "download_url": f"/api/student/download/{profile.id}"}), 200


@student_bp.route("/download/<int:pid>", methods=["GET"])
@jwt_required(locations=["headers", "query_string"])
def download_csv(pid):
    user, profile = get_student_user()
    if not user or profile.id != pid:
        return jsonify({"error": "Not authorized"}), 403
    export_dir = current_app.config.get("EXPORT_FOLDER", "exports")
    filepath = os.path.join(export_dir, f"applications_{pid}.csv")
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found. Please export first."}), 404
    return send_file(filepath, as_attachment=True, download_name="placement_applications.csv")
