from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # admin / company / student
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    company_profile = db.relationship("CompanyProfile", backref="user", uselist=False, cascade="all,delete-orphan")
    student_profile = db.relationship("StudentProfile", backref="user", uselist=False, cascade="all,delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CompanyProfile(db.Model):
    __tablename__ = "company_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    industry = db.Column(db.String(100), default="")
    hr_contact = db.Column(db.String(120), default="")
    hr_phone = db.Column(db.String(20), default="")
    website = db.Column(db.String(200), default="")
    logo_url = db.Column(db.String(300), default="")
    approval_status = db.Column(db.String(20), default="pending")  # pending / approved / rejected
    is_blacklisted = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    drives = db.relationship("PlacementDrive", backref="company", cascade="all,delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "industry": self.industry,
            "hr_contact": self.hr_contact,
            "hr_phone": self.hr_phone,
            "website": self.website,
            "logo_url": self.logo_url,
            "approval_status": self.approval_status,
            "is_blacklisted": self.is_blacklisted,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class StudentProfile(db.Model):
    __tablename__ = "student_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, unique=True)
    name = db.Column(db.String(150), nullable=False)
    roll_no = db.Column(db.String(50), unique=True, nullable=False)
    branch = db.Column(db.String(100), nullable=False)
    cgpa = db.Column(db.Float, default=0.0)
    year = db.Column(db.Integer, default=4)
    phone = db.Column(db.String(20), default="")
    resume_path = db.Column(db.String(300), default="")
    skills = db.Column(db.Text, default="")
    is_blacklisted = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    applications = db.relationship("Application", backref="student", cascade="all,delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "roll_no": self.roll_no,
            "branch": self.branch,
            "cgpa": self.cgpa,
            "year": self.year,
            "phone": self.phone,
            "resume_path": self.resume_path,
            "skills": self.skills,
            "is_blacklisted": self.is_blacklisted,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PlacementDrive(db.Model):
    __tablename__ = "placement_drives"
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company_profiles.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    job_type = db.Column(db.String(50), default="Full-Time")  # Full-Time / Internship
    eligibility_branch = db.Column(db.String(300), default="All")
    min_cgpa = db.Column(db.Float, default=0.0)
    eligibility_year = db.Column(db.Integer, default=4)
    package_lpa = db.Column(db.Float, default=0.0)
    location = db.Column(db.String(150), default="")
    deadline = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), default="pending")  # pending / approved / closed
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    applications = db.relationship("Application", backref="drive", cascade="all,delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "company_id": self.company_id,
            "company_name": self.company.name if self.company else "",
            "title": self.title,
            "description": self.description,
            "job_type": self.job_type,
            "eligibility_branch": self.eligibility_branch,
            "min_cgpa": self.min_cgpa,
            "eligibility_year": self.eligibility_year,
            "package_lpa": self.package_lpa,
            "location": self.location,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "application_count": len(self.applications) if self.applications else 0,
        }


class Application(db.Model):
    __tablename__ = "applications"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id"), nullable=False)
    drive_id = db.Column(db.Integer, db.ForeignKey("placement_drives.id"), nullable=False)
    applied_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), default="applied")  # applied / shortlisted / selected / rejected
    remarks = db.Column(db.Text, default="")

    __table_args__ = (db.UniqueConstraint("student_id", "drive_id", name="uq_student_drive"),)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "student_name": self.student.name if self.student else "",
            "student_roll": self.student.roll_no if self.student else "",
            "student_branch": self.student.branch if self.student else "",
            "student_cgpa": self.student.cgpa if self.student else 0,
            "drive_id": self.drive_id,
            "drive_title": self.drive.title if self.drive else "",
            "company_name": self.drive.company.name if self.drive and self.drive.company else "",
            "applied_at": self.applied_at.isoformat() if self.applied_at else None,
            "status": self.status,
            "remarks": self.remarks,
        }
