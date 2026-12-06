from celery import shared_task
import csv
import os


@shared_task(name="export_applications_csv")
def export_applications_csv(student_profile_id):
    """Export student applications as CSV file."""
    from app import create_app
    app = create_app()
    with app.app_context():
        from models import Application, StudentProfile
        profile = StudentProfile.query.get(student_profile_id)
        if not profile:
            return {"error": "Student not found"}

        export_dir = app.config.get("EXPORT_FOLDER", "exports")
        os.makedirs(export_dir, exist_ok=True)
        filepath = os.path.join(export_dir, f"applications_{profile.id}.csv")

        apps = Application.query.filter_by(student_id=profile.id).all()
        with open(filepath, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Student ID", "Roll No", "Company Name", "Drive Title", "Application Status", "Applied Date"])
            for a in apps:
                writer.writerow([
                    profile.id,
                    profile.roll_no,
                    a.drive.company.name if a.drive and a.drive.company else "",
                    a.drive.title if a.drive else "",
                    a.status,
                    a.applied_at.strftime("%Y-%m-%d") if a.applied_at else "",
                ])

        return {"message": "Export complete", "file": filepath}
