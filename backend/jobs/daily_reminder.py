import requests
from celery import shared_task
from datetime import datetime, timezone, timedelta


@shared_task(name="send_daily_reminders")
def send_daily_reminders():
    """Send daily reminders about upcoming placement drive deadlines."""
    from app import create_app
    app = create_app()
    with app.app_context():
        from models import PlacementDrive, StudentProfile
        from extensions import mail
        from flask_mail import Message

        now = datetime.now(timezone.utc)
        upcoming_deadline = now + timedelta(days=3)

        # Find drives with deadlines within the next 3 days
        drives = PlacementDrive.query.filter(
            PlacementDrive.status == "approved",
            PlacementDrive.deadline.isnot(None),
            PlacementDrive.deadline >= now,
            PlacementDrive.deadline <= upcoming_deadline,
        ).all()

        if not drives:
            return {"message": "No upcoming deadlines"}

        students = StudentProfile.query.filter_by(is_blacklisted=False).all()

        # Try Google Chat Webhook
        webhook_url = app.config.get("GCHAT_WEBHOOK_URL", "")
        if webhook_url:
            for drive in drives:
                text = (
                    f"📢 *Placement Reminder*\n"
                    f"Drive: {drive.title}\n"
                    f"Company: {drive.company.name}\n"
                    f"Deadline: {drive.deadline.strftime('%Y-%m-%d %H:%M')}\n"
                    f"Package: {drive.package_lpa} LPA\n"
                    f"Apply now!"
                )
                try:
                    requests.post(webhook_url, json={"text": text}, timeout=10)
                except Exception:
                    pass

        # Try email
        try:
            for student in students:
                user = student.user
                if not user or not user.email:
                    continue
                drive_list = "\n".join(
                    f"- {d.title} ({d.company.name}) — Deadline: {d.deadline.strftime('%Y-%m-%d')}"
                    for d in drives
                )
                msg = Message(
                    subject="Upcoming Placement Drive Deadlines",
                    recipients=[user.email],
                    body=f"Hi {student.name},\n\nUpcoming placement drive deadlines:\n\n{drive_list}\n\nApply before the deadline!\n\n— Placement Portal",
                )
                mail.send(msg)
        except Exception:
            pass

        return {"message": f"Reminders sent for {len(drives)} drives to {len(students)} students"}
