from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db, cache, mail
from flask_mail import Message
from models import User, CompanyProfile, StudentProfile, PlacementDrive, Application
from datetime import datetime

admin_bp = Blueprint("admin", __name__)


def require_admin():
    uid = int(get_jwt_identity())
    user = User.query.get(uid)
    if not user or user.role != "admin":
        return None
    return user


# ── Dashboard ──────────────────────────────────────────────
@admin_bp.route("/dashboard", methods=["GET"])
@jwt_required()
def dashboard():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403

    @cache.cached(timeout=60, key_prefix="admin_dashboard")
    def get_stats():
        return {
            "total_students": StudentProfile.query.count(),
            "total_companies": CompanyProfile.query.count(),
            "total_drives": PlacementDrive.query.count(),
            "pending_companies": CompanyProfile.query.filter_by(approval_status="pending").count(),
            "pending_drives": PlacementDrive.query.filter_by(status="pending").count(),
            "total_applications": Application.query.count(),
            "selected_students": Application.query.filter_by(status="selected").count(),
        }

    return jsonify(get_stats()), 200


# ── Companies ──────────────────────────────────────────────
@admin_bp.route("/companies", methods=["GET"])
@jwt_required()
def list_companies():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    status = request.args.get("status")
    q = CompanyProfile.query
    if status:
        q = q.filter_by(approval_status=status)
    companies = q.order_by(CompanyProfile.created_at.desc()).all()
    return jsonify([c.to_dict() for c in companies]), 200


@admin_bp.route("/companies/<int:cid>/approve", methods=["PUT"])
@jwt_required()
def approve_company(cid):
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    data = request.get_json()
    action = data.get("action")  # approve / reject
    company = CompanyProfile.query.get(cid)
    if not company:
        return jsonify({"error": "Company not found"}), 404
    if action == "approve":
        company.approval_status = "approved"
    elif action == "reject":
        company.approval_status = "rejected"
    else:
        return jsonify({"error": "Action must be 'approve' or 'reject'"}), 400
    db.session.commit()
    cache.delete("admin_dashboard")
    return jsonify({"message": f"Company {action}d", "company": company.to_dict()}), 200


# ── Drives ─────────────────────────────────────────────────
@admin_bp.route("/drives", methods=["GET"])
@jwt_required()
def list_drives():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    status = request.args.get("status")
    q = PlacementDrive.query
    if status:
        q = q.filter_by(status=status)
    drives = q.order_by(PlacementDrive.created_at.desc()).all()
    return jsonify([d.to_dict() for d in drives]), 200


@admin_bp.route("/drives/<int:did>/approve", methods=["PUT"])
@jwt_required()
def approve_drive(did):
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    data = request.get_json()
    action = data.get("action")
    drive = PlacementDrive.query.get(did)
    if not drive:
        return jsonify({"error": "Drive not found"}), 404
    if action == "approve":
        drive.status = "approved"
    elif action == "reject":
        drive.status = "rejected"
    elif action == "close":
        drive.status = "closed"
    else:
        return jsonify({"error": "Invalid action"}), 400
    db.session.commit()
    cache.delete("admin_dashboard")
    cache.delete("approved_drives")
    return jsonify({"message": f"Drive {action}d", "drive": drive.to_dict()}), 200


# ── Applications ───────────────────────────────────────────
@admin_bp.route("/applications", methods=["GET"])
@jwt_required()
def list_applications():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    apps = Application.query.order_by(Application.applied_at.desc()).all()
    return jsonify([a.to_dict() for a in apps]), 200


# ── Students ───────────────────────────────────────────────
@admin_bp.route("/students", methods=["GET"])
@jwt_required()
def list_students():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    students = StudentProfile.query.order_by(StudentProfile.created_at.desc()).all()
    return jsonify([s.to_dict() for s in students]), 200


# ── Blacklist / Deactivate ─────────────────────────────────
@admin_bp.route("/users/<int:uid>/blacklist", methods=["PUT"])
@jwt_required()
def toggle_blacklist(uid):
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    user = User.query.get(uid)
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json()
    blacklisted = data.get("blacklisted", True)
    if user.role == "company" and user.company_profile:
        user.company_profile.is_blacklisted = blacklisted
    elif user.role == "student" and user.student_profile:
        user.student_profile.is_blacklisted = blacklisted
    user.is_active = not blacklisted
    db.session.commit()
    cache.delete("admin_dashboard")
    return jsonify({"message": f"User {'blacklisted' if blacklisted else 'unblacklisted'}"}), 200


# ── Search ─────────────────────────────────────────────────
@admin_bp.route("/search", methods=["GET"])
@jwt_required()
def search():
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"companies": [], "students": []}), 200
    pattern = f"%{q}%"
    companies = CompanyProfile.query.filter(
        (CompanyProfile.name.ilike(pattern)) | (CompanyProfile.industry.ilike(pattern))
    ).all()
    students = StudentProfile.query.filter(
        (StudentProfile.name.ilike(pattern))
        | (StudentProfile.roll_no.ilike(pattern))
        | (StudentProfile.branch.ilike(pattern))
    ).all()
    return jsonify({
        "companies": [c.to_dict() for c in companies],
        "students": [s.to_dict() for s in students],
    }), 200


# ── Test Email (Demo Feature) ──────────────────────────────
@admin_bp.route("/test-email", methods=["POST"])
@jwt_required()
def send_test_email():
    """Send a test email for demonstration purposes"""
    if not require_admin():
        return jsonify({"error": "Admin access required"}), 403
    
    data = request.get_json()
    recipient_email = data.get("email")
    custom_message = data.get("custom_message")
    
    if not recipient_email:
        return jsonify({"error": "Email address is required"}), 400
    
    # Check if email is configured
    from flask import current_app
    if not current_app.config.get("MAIL_USERNAME") or not current_app.config.get("MAIL_PASSWORD"):
        return jsonify({
            "error": "Email not configured",
            "details": "Please configure MAIL_USERNAME and MAIL_PASSWORD in your .env file"
        }), 500
    
    try:
        if custom_message:
            # Send custom message
            msg = Message(
                subject="📧 Message from Placement Portal",
                recipients=[recipient_email],
                html=f"""
                <html>
                <head>
                    <style>
                        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f4f6f9; padding: 20px; }}
                        .container {{ max-width: 600px; margin: auto; background: white; border-radius: 10px; padding: 30px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }}
                        .header {{ background: linear-gradient(135deg, #10b981 0%, #059669 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; margin-bottom: 20px; }}
                        h1 {{ margin: 0; font-size: 24px; }}
                        .content {{ color: #333; line-height: 1.6; white-space: pre-wrap; }}
                        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 2px solid #e5e7eb; color: #6b7280; font-size: 14px; text-align: center; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h1>📧 Placement Portal</h1>
                        </div>
                        <div class="content">
                            {custom_message}
                        </div>
                        <div class="footer">
                            <p>Sent on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
                            <p style="font-size: 12px; color: #9ca3af;">Placement Portal Administration</p>
                        </div>
                    </div>
                </body>
                </html>
                """
            )
        else:
            # Send default placement drive deadline warning
            msg = Message(
                subject="⚠️ URGENT: Placement Drive Deadline Approaching",
                recipients=[recipient_email],
                html=f"""
                <html>
                <head>
                    <style>
                        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f4f6f9; padding: 20px; }}
                        .container {{ max-width: 600px; margin: auto; background: white; border-radius: 10px; padding: 30px; box-shadow: 0 4px 12px rgba(0,0,0,0.1); }}
                        .header {{ background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%); color: white; padding: 20px; border-radius: 8px; text-align: center; margin-bottom: 20px; }}
                        h1 {{ margin: 0; font-size: 24px; }}
                        .content {{ color: #333; line-height: 1.6; }}
                        .warning {{ background: #fef2f2; border-left: 4px solid #dc2626; padding: 15px; margin: 20px 0; border-radius: 4px; }}
                        .drive-details {{ background: #f9fafb; padding: 20px; border-radius: 8px; margin: 20px 0; }}
                        .deadline {{ font-size: 18px; font-weight: bold; color: #dc2626; text-align: center; padding: 15px; background: #fef2f2; border-radius: 8px; margin: 20px 0; }}
                        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 2px solid #e5e7eb; color: #6b7280; font-size: 14px; text-align: center; }}
                        .cta {{ text-align: center; margin: 25px 0; }}
                        .btn {{ display: inline-block; background: #10b981; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: 600; }}
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h1>⚠️ DEADLINE ALERT</h1>
                            <p style="margin: 10px 0 0 0; font-size: 14px;">Placement Portal - Urgent Notice</p>
                        </div>
                        
                        <div class="content">
                            <div class="warning">
                                <strong>⏰ URGENT REMINDER:</strong> The deadline for the following placement drive is approaching fast!
                            </div>
                            
                            <div class="drive-details">
                                <h3 style="margin-top: 0; color: #10b981;">📋 Drive Details</h3>
                                <p><strong>Company:</strong> TechCorp Solutions Pvt. Ltd.</p>
                                <p><strong>Position:</strong> Software Development Engineer</p>
                                <p><strong>Package:</strong> ₹12.5 LPA</p>
                                <p><strong>Location:</strong> Bangalore, India</p>
                                <p><strong>Eligibility:</strong> CSE, IT, ECE | Min CGPA: 7.0</p>
                            </div>
                            
                            <div class="deadline">
                                🚨 DEADLINE: March 15, 2026 (11:59 PM)
                            </div>
                            
                            <p><strong>Don't miss this opportunity!</strong> This is a reminder that you have limited time left to submit your application for this placement drive.</p>
                            
                            <div class="cta">
                                <a href="#" class="btn">Apply Now</a>
                            </div>
                            
                            <p style="font-size: 14px; color: #6b7280;">
                                <strong>Next Steps:</strong><br>
                                1. Login to the Placement Portal<br>
                                2. Navigate to "Browse Drives"<br>
                                3. Find the TechCorp drive and click "Apply Now"<br>
                                4. Ensure your profile and resume are updated
                            </p>
                        </div>
                        
                        <div class="footer">
                            <p>Automated reminder sent on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
                            <p style="font-size: 12px; color: #9ca3af;">Placement Portal - Don't let opportunities slip away!</p>
                        </div>
                    </div>
                </body>
                </html>
                """
            )
        
        mail.send(msg)
        return jsonify({
            "message": "Email sent successfully",
            "recipient": recipient_email,
            "type": "custom" if custom_message else "default",
            "sent_at": datetime.now().isoformat()
        }), 200
        
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print("EMAIL ERROR:", error_details)  # Log to console
        return jsonify({
            "error": "Failed to send email",
            "details": str(e)
        }), 500
