# Placement Portal Application V2

## Overview

The **Placement Portal Application** is a campus recruitment management system designed to streamline the interaction between University Administrators, Recruiting Companies, and Students. It supports an end-to-end recruitment lifecycle, from company registration and placement drive creation to student applications, eligibility checks, and automated reporting.

## Technology Stack

- **Frontend:** Vue.js 3 (via CDN), Bootstrap 5, Vanilla CSS (Light Theme with Emerald Green `#10b981` accents)
- **Backend:** Python 3.8+, Flask, Flask-SQLAlchemy, Flask-JWT-Extended, Flask-Caching, Flask-Mail
- **Database:** SQLite (`backend/placement_portal.db` by default, swappable via SQLAlchemy)
- **Caching & Broker:** Redis (for caching and asynchronous task queueing)
- **Background Jobs:** Celery (task queueing and scheduled jobs via Celery Beat)

## Project Structure

```text
PlacementPortalSite/
├── backend/
│   ├── api/                 # Blueprints: auth, admin, company, student
│   ├── jobs/                # Celery background & scheduled tasks
│   ├── exports/             # Generated CSV exports
│   ├── uploads/             # Uploaded student resumes
│   ├── app.py               # Main Flask application factory & SPA server
│   ├── config.py            # Centralized configuration (.env loader)
│   ├── extensions.py        # SQLAlchemy, JWT, Cache, Mail instances
│   ├── models.py            # SQLAlchemy ORM models
│   ├── seed.py              # Default admin account seeder
│   ├── requirements.txt     # Python dependencies
│   └── .env                 # Local environment variables (gitignored)
├── frontend/
│   ├── static/
│   │   ├── css/style.css
│   │   └── js/app.js        # Vue 3 SPA (routes, state, views)
│   └── templates/
│       └── index.html       # SPA entry HTML served by Flask
├── .gitignore
└── README.md
```

## User Roles, Capabilities & Portal Access

All three portals (**Admin**, **Company**, and **Student**) share the same login page at **http://localhost:5000/#/login**. After signing in, the app checks your role and automatically redirects you to `#/admin`, `#/company`, or `#/student`.

### 1. Administrator (`#/admin`)
Oversees the entire portal ecosystem:
- **Dashboard:** View high-level platform statistics.
- **Company Management:** Approve, reject, or blacklist registered companies.
- **Drive Management:** Review and approve placement drives before they appear to students.
- **Student Management:** View student profiles and blacklist accounts if needed.
- **Email & Global Search:** Send custom emails or placement drive warnings, and search across companies and students.

#### Default Admin Login Credentials
On first startup, `backend/seed.py` automatically seeds a default administrator account:
- **Login URL:** `http://localhost:5000/#/login`
- **Email:** `admin@ppa.com`
- **Password:** `admin123`

### 2. Company (`#/company`)
Recruiting organizations offering placement opportunities:
- **Access:** Register at **http://localhost:5000/#/register/company**, then sign in at `#/login`.
- **Approval:** Newly registered companies can log in, but an **Admin must approve the company** (via `#/admin/companies`) before the company can create placement drives.
- **Features:** Maintain company profile/HR contacts, create placement drives with eligibility criteria (CGPA, branch, year) and deadlines, and manage applicant statuses (`Applied`, `Shortlisted`, `Selected`, `Rejected`).

### 3. Student (`#/student`)
Candidates applying for placement opportunities:
- **Access:** Register at **http://localhost:5000/#/register/student**, then sign in immediately at `#/login` (no admin approval required).
- **Features:** Manage academic profile (skills, CGPA, branch) and upload resumes, browse and filter approved drives, one-click apply with automatic eligibility validation, track application history, and request asynchronous CSV exports of applications.

> **Tip:** Because JWT tokens are stored in `localStorage`, use separate browser profiles or an Incognito/Private window if you want to stay logged into multiple roles simultaneously.

## Advanced Features & Security

- **Role-Based Access Control (RBAC):** JWT-enforced API routes (`/api/auth`, `/api/admin`, `/api/company`, `/api/student`) and frontend Vue Router guards (`router.beforeEach`) prevent unauthorized access across roles.
- **Password Hashing:** Passwords are stored hashed via Werkzeug security helpers.
- **Caching:** Supports Redis or `SimpleCache` fallback if Redis is unavailable.
- **Asynchronous & Scheduled Tasks (Celery):**
  - **Student CSV Exports** (`jobs/export_csv.py`)
  - **Daily Reminders** (`jobs/daily_reminder.py`, every 24h)
  - **Monthly Reports** (`jobs/monthly_report.py`, ~30 days)

---

## Installation & Running Guide

### Prerequisites

1. **Python 3.8+** (On Windows, check **"Add Python to PATH"** during installation.)
2. **Redis** (Required for Celery background jobs and Redis caching)
   - **Linux:** `sudo apt install redis-server`
   - **macOS:** `brew install redis`
   - **Windows:** Use WSL2 (`sudo apt install redis-server`), Docker (`docker run -d -p 6379:6379 redis`), or a Windows Redis build.
3. **Git** (optional)

### 1. Create a Virtual Environment (Root Folder)

You only need **one** virtual environment in the project root (the `frontend/` directory only contains static HTML/CSS/JS served by Flask):

**Linux / macOS:**
```bash
cd PlacementPortalSite
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (Command Prompt):**
```cmd
cd PlacementPortalSite
python -m venv .venv
.venv\Scripts\activate
```

### 2. Install Python Dependencies

```bash
pip install -r backend/requirements.txt python-dotenv
```

*(Note: `python-dotenv` is imported by `backend/config.py` to load `backend/.env`.)*

### 3. Configure Environment Variables (Optional)

The app works locally with default settings (SQLite + local Redis). To customize secrets, Redis URLs, or SMTP email settings, create or edit `backend/.env`:

```env
SECRET_KEY="your-secret-key-here"
JWT_SECRET_KEY="your-jwt-secret-key-here"

# Redis / Celery
CELERY_BROKER_URL="redis://localhost:6379/1"
CELERY_RESULT_BACKEND="redis://localhost:6379/1"

# Email Configuration (example for Gmail App Password)
MAIL_SERVER="smtp.gmail.com"
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME="your-actual-email@gmail.com"
MAIL_PASSWORD="your-gmail-app-password"
MAIL_DEFAULT_SENDER="noreply@ppa.com"
```

### 4. Start Redis

- **Linux:** `redis-server` (or `sudo systemctl start redis-server`)
- **macOS:** `brew services start redis` (or `redis-server`)
- **Docker:** `docker run -d -p 6379:6379 redis`
- **Windows (WSL):** `sudo service redis-server start`

### 5. Run the Application

Change into `backend/` (required so `app.py` resolves `../frontend/static` and `../frontend/templates` correctly) with your virtual environment activated:

**Linux / macOS:**
```bash
cd backend
python3 app.py
```

**Windows:**
```cmd
cd backend
python app.py
```

The database (`backend/placement_portal.db`) is automatically created and seeded on first launch. Open **http://localhost:5000** in your browser.

### 6. Start Celery Background Workers (Optional)

To enable CSV exports, daily reminders, and monthly reports, open two separate terminals with your virtual environment activated in `backend/`:

**Celery Worker:**
```bash
cd backend
celery -A app.celery worker --loglevel=info
```

**Celery Beat Scheduler:**
```bash
cd backend
celery -A app.celery beat --loglevel=info
```

---

## Troubleshooting

| Issue | Fix |
|---|---|
| `python` not recognized (Windows) | Reinstall Python with **"Add Python to PATH"** checked, or use `py`. |
| Virtual environment won't activate (Windows) | Try `.venv\Scripts\activate.bat` in CMD or `.venv\Scripts\Activate.ps1` in PowerShell. |
| Redis connection errors | Ensure `redis-server` is running on port `6379`. |
| Email failed to send | Verify `MAIL_USERNAME` / `MAIL_PASSWORD` in `backend/.env` (Gmail requires 2-Step Verification and a 16-character App Password). |
