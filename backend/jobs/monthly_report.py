from celery import shared_task
from datetime import datetime, timezone, timedelta


@shared_task(name="generate_monthly_report")
def generate_monthly_report():
    """Generate monthly placement activity report and send to admin via email."""
    from app import create_app
    app = create_app()
    with app.app_context():
        from models import User, PlacementDrive, Application, CompanyProfile, StudentProfile
        from extensions import mail
        from flask_mail import Message

        now = datetime.now(timezone.utc)
        first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_end = first_of_month - timedelta(seconds=1)
        last_month_start = last_month_end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Stats for last month
        drives_conducted = PlacementDrive.query.filter(
            PlacementDrive.created_at >= last_month_start,
            PlacementDrive.created_at <= last_month_end,
        ).count()

        apps_submitted = Application.query.filter(
            Application.applied_at >= last_month_start,
            Application.applied_at <= last_month_end,
        ).count()

        students_selected = Application.query.filter(
            Application.applied_at >= last_month_start,
            Application.applied_at <= last_month_end,
            Application.status == "selected",
        ).count()

        total_companies = CompanyProfile.query.filter_by(approval_status="approved").count()
        total_students = StudentProfile.query.count()

        month_name = last_month_start.strftime("%B %Y")

        html_report = f"""
        <html>
        <head>
            <style>
                body {{ font-family: 'Segoe UI', sans-serif; background: #f4f6f9; padding: 20px; }}
                .container {{ max-width: 600px; margin: auto; background: white; border-radius: 8px; padding: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
                h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
                .stat {{ display: flex; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #eee; }}
                .stat-label {{ color: #666; }}
                .stat-value {{ font-weight: 700; color: #2c3e50; font-size: 1.2em; }}
                .footer {{ margin-top: 20px; color: #999; font-size: 0.85em; text-align: center; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 Monthly Placement Report — {month_name}</h1>
                <div class="stat"><span class="stat-label">Drives Conducted</span><span class="stat-value">{drives_conducted}</span></div>
                <div class="stat"><span class="stat-label">Applications Submitted</span><span class="stat-value">{apps_submitted}</span></div>
                <div class="stat"><span class="stat-label">Students Selected</span><span class="stat-value">{students_selected}</span></div>
                <div class="stat"><span class="stat-label">Total Registered Companies</span><span class="stat-value">{total_companies}</span></div>
                <div class="stat"><span class="stat-label">Total Registered Students</span><span class="stat-value">{total_students}</span></div>
                <div class="footer">Generated on {now.strftime('%Y-%m-%d %H:%M UTC')} — Placement Portal</div>
            </div>
        </body>
        </html>
        """

        # Send to admin
        admin = User.query.filter_by(role="admin").first()
        if admin:
            try:
                msg = Message(
                    subject=f"Monthly Placement Report — {month_name}",
                    recipients=[admin.email],
                    html=html_report,
                )
                mail.send(msg)
            except Exception:
                pass

        return {"message": f"Monthly report generated for {month_name}", "html": html_report}
