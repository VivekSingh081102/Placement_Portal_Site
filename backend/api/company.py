from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timezone
from extensions import db, cache
from models import User, CompanyProfile, PlacementDrive, Application

company_bp = Blueprint("company", __name__)


def get_company_user():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if not user or user.role != "company":
        return None, None
    return user, user.company_profile


# ── Profile ────────────────────────────────────────────────
@company_bp.route("/profile", methods=["GET"])
@jwt_required()
def get_profile():
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    return jsonify(profile.to_dict()), 200


@company_bp.route("/profile", methods=["PUT"])
@jwt_required()
def update_profile():
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    data = request.get_json()
    for field in ["name", "description", "industry", "hr_contact", "hr_phone", "website", "logo_url"]:
        if field in data:
            setattr(profile, field, data[field])
    db.session.commit()
    return jsonify({"message": "Profile updated", "profile": profile.to_dict()}), 200


# ── Drives ─────────────────────────────────────────────────
@company_bp.route("/drives", methods=["GET"])
@jwt_required()
def list_drives():
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    drives = PlacementDrive.query.filter_by(company_id=profile.id).order_by(PlacementDrive.created_at.desc()).all()
    return jsonify([d.to_dict() for d in drives]), 200


@company_bp.route("/drives", methods=["POST"])
@jwt_required()
def create_drive():
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    if profile.approval_status != "approved":
        return jsonify({"error": "Your company must be approved before creating drives"}), 403
    if profile.is_blacklisted:
        return jsonify({"error": "Your company has been blacklisted"}), 403

    data = request.get_json()
    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "Job title is required"}), 400

    deadline = None
    if data.get("deadline"):
        try:
            deadline = datetime.fromisoformat(data["deadline"].replace("Z", "+00:00"))
        except Exception:
            deadline = None

    drive = PlacementDrive(
        company_id=profile.id,
        title=title,
        description=data.get("description", ""),
        job_type=data.get("job_type", "Full-Time"),
        eligibility_branch=data.get("eligibility_branch", "All"),
        min_cgpa=float(data.get("min_cgpa", 0)),
        eligibility_year=int(data.get("eligibility_year", 4)),
        package_lpa=float(data.get("package_lpa", 0)),
        location=data.get("location", ""),
        deadline=deadline,
        status="pending",
    )
    db.session.add(drive)
    db.session.commit()
    cache.delete("admin_dashboard")
    return jsonify({"message": "Drive created (pending admin approval)", "drive": drive.to_dict()}), 201


@company_bp.route("/drives/<int:did>", methods=["GET"])
@jwt_required()
def get_drive(did):
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    drive = PlacementDrive.query.get(did)
    if not drive or drive.company_id != profile.id:
        return jsonify({"error": "Drive not found"}), 404
    return jsonify(drive.to_dict()), 200


@company_bp.route("/drives/<int:did>", methods=["PUT"])
@jwt_required()
def update_drive(did):
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    drive = PlacementDrive.query.get(did)
    if not drive or drive.company_id != profile.id:
        return jsonify({"error": "Drive not found"}), 404

    data = request.get_json()
    for field in ["title", "description", "job_type", "eligibility_branch", "location"]:
        if field in data:
            setattr(drive, field, data[field])
    if "min_cgpa" in data:
        drive.min_cgpa = float(data["min_cgpa"])
    if "eligibility_year" in data:
        drive.eligibility_year = int(data["eligibility_year"])
    if "package_lpa" in data:
        drive.package_lpa = float(data["package_lpa"])
    if "deadline" in data and data["deadline"]:
        try:
            drive.deadline = datetime.fromisoformat(data["deadline"].replace("Z", "+00:00"))
        except Exception:
            pass
    db.session.commit()
    cache.delete("approved_drives")
    return jsonify({"message": "Drive updated", "drive": drive.to_dict()}), 200


@company_bp.route("/drives/<int:did>", methods=["DELETE"])
@jwt_required()
def delete_drive(did):
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    drive = PlacementDrive.query.get(did)
    if not drive or drive.company_id != profile.id:
        return jsonify({"error": "Drive not found"}), 404
    db.session.delete(drive)
    db.session.commit()
    cache.delete("admin_dashboard")
    cache.delete("approved_drives")
    return jsonify({"message": "Drive deleted"}), 200


# ── Applications Management ───────────────────────────────
@company_bp.route("/drives/<int:did>/applications", methods=["GET"])
@jwt_required()
def drive_applications(did):
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    drive = PlacementDrive.query.get(did)
    if not drive or drive.company_id != profile.id:
        return jsonify({"error": "Drive not found"}), 404
    apps = Application.query.filter_by(drive_id=did).order_by(Application.applied_at.desc()).all()
    return jsonify([a.to_dict() for a in apps]), 200


@company_bp.route("/applications/<int:aid>/status", methods=["PUT"])
@jwt_required()
def update_application_status(aid):
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    app = Application.query.get(aid)
    if not app:
        return jsonify({"error": "Application not found"}), 404
    # verify ownership
    drive = PlacementDrive.query.get(app.drive_id)
    if not drive or drive.company_id != profile.id:
        return jsonify({"error": "Not authorized"}), 403

    data = request.get_json()
    new_status = data.get("status")
    if new_status not in ("applied", "shortlisted", "selected", "rejected"):
        return jsonify({"error": "Invalid status"}), 400
    app.status = new_status
    if "remarks" in data:
        app.remarks = data["remarks"]
    db.session.commit()
    cache.delete("admin_dashboard")
    return jsonify({"message": "Status updated", "application": app.to_dict()}), 200


# ── Dashboard Stats ────────────────────────────────────────
@company_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():
    user, profile = get_company_user()
    if not user:
        return jsonify({"error": "Company access required"}), 403
    drives = PlacementDrive.query.filter_by(company_id=profile.id).all()
    total_apps = sum(len(d.applications) for d in drives)
    selected = sum(1 for d in drives for a in d.applications if a.status == "selected")
    return jsonify({
        "profile": profile.to_dict(),
        "total_drives": len(drives),
        "total_applications": total_apps,
        "total_selected": selected,
    }), 200
