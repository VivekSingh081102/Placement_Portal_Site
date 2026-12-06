from models import User
from extensions import db


def seed_admin():
    """Create admin user if it doesn't exist."""
    admin = User.query.filter_by(role="admin").first()
    if not admin:
        admin = User(email="admin@ppa.com", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("[SEED] Admin user created: admin@ppa.com / admin123")
    else:
        print("[SEED] Admin user already exists.")
