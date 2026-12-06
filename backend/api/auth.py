from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from extensions import db
from models import User, CompanyProfile, StudentProfile

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=data["email"]).first()
    if not user or not user.check_password(data["password"]):
        return jsonify({"error": "Invalid email or password"}), 401

    if not user.is_active:
        return jsonify({"error": "Your account has been deactivated"}), 403

    # Check blacklist
    if user.role == "company" and user.company_profile and user.company_profile.is_blacklisted:
        return jsonify({"error": "Your company has been blacklisted"}), 403
    if user.role == "student" and user.student_profile and user.student_profile.is_blacklisted:
        return jsonify({"error": "Your account has been blacklisted"}), 403

    token = create_access_token(identity=str(user.id))

    profile = None
    if user.role == "company" and user.company_profile:
        profile = user.company_profile.to_dict()
    elif user.role == "student" and user.student_profile:
        profile = user.student_profile.to_dict()

    return jsonify({
        "token": token,
        "user": user.to_dict(),
        "profile": profile,
    }), 200


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    email = data.get("email", "").strip()
    password = data.get("password", "").strip()
    role = data.get("role", "").strip()

    if not email or not password or not role:
        return jsonify({"error": "Email, password and role are required"}), 400

    if role not in ("student", "company"):
        return jsonify({"error": "Role must be 'student' or 'company'"}), 400

    if len(password) < 4:
        return jsonify({"error": "Password must be at least 4 characters"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    if role == "company":
        name = data.get("company_name", "").strip()
        if not name:
            db.session.rollback()
            return jsonify({"error": "Company name is required"}), 400
        profile = CompanyProfile(
            user_id=user.id,
            name=name,
            description=data.get("description", ""),
            industry=data.get("industry", ""),
            hr_contact=data.get("hr_contact", email),
            hr_phone=data.get("hr_phone", ""),
            website=data.get("website", ""),
        )
        db.session.add(profile)
    elif role == "student":
        name = data.get("name", "").strip()
        roll_no = data.get("roll_no", "").strip()
        branch = data.get("branch", "").strip()
        if not name or not roll_no or not branch:
            db.session.rollback()
            return jsonify({"error": "Name, Roll No and Branch are required"}), 400
        if StudentProfile.query.filter_by(roll_no=roll_no).first():
            db.session.rollback()
            return jsonify({"error": "Roll number already registered"}), 409
        profile = StudentProfile(
            user_id=user.id,
            name=name,
            roll_no=roll_no,
            branch=branch,
            cgpa=float(data.get("cgpa", 0)),
            year=int(data.get("year", 4)),
            phone=data.get("phone", ""),
            skills=data.get("skills", ""),
        )
        db.session.add(profile)

    db.session.commit()
    return jsonify({"message": f"{role.capitalize()} registered successfully"}), 201


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if not user:
        return jsonify({"error": "User not found"}), 404

    profile = None
    if user.role == "company" and user.company_profile:
        profile = user.company_profile.to_dict()
    elif user.role == "student" and user.student_profile:
        profile = user.student_profile.to_dict()

    return jsonify({"user": user.to_dict(), "profile": profile}), 200
