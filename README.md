# ICMS — Integrated Company Management System

A full-stack web application built with **Flask + SQLAlchemy + Flask-Login**,
covering all 8 core modules: Employee Management, Time & Attendance, Document
Management, Facility Management, Risk Management, Sales Management, Financial
Management, and Project Management — with role-based access control for
Admin, HR Manager, Facility Manager, Sales Manager, Finance Manager, Project
Manager, and Employee roles.

## Quick Start

```bash
# 1. Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the database with an admin account + demo data
python seed.py

# 4. Run the app
python app.py
```

Then open **http://localhost:5000** in your browser.

## Demo Logins (password: `password123` for all)

| Username     | Role              |
|--------------|-------------------|
| admin        | Administrator     |
| hmanager     | HR Manager        |
| fmanager     | Facility Manager  |
| smanager     | Sales Manager     |
| finmanager   | Finance Manager   |
| pmanager     | Project Manager   |
| jdoe         | Employee          |

## Project Layout

```
icms/
├── app.py                 # Flask application factory + entry point
├── config.py               # Configuration (DB URI, secret key, uploads)
├── extensions.py            # SQLAlchemy + Flask-Login instances
├── models.py                # All database models (20+ tables, all 8 modules)
├── seed.py                  # Creates admin/demo users + sample records
├── requirements.txt
├── blueprints/               # One blueprint (module) per file
│   ├── auth.py               # Login/logout + user & role management
│   ├── dashboard.py           # Role-aware overview/home page
│   ├── employees.py            # Employee profiles + performance appraisals
│   ├── attendance.py            # Clock in/out, leave requests, reports
│   ├── documents.py              # Upload, versioning, role-based access
│   ├── facility.py                # Maintenance requests, usage, vendors
│   ├── risk.py                     # Risk register + incident tracking
│   ├── sales.py                     # Lead pipeline, targets, commissions
│   ├── finance.py                    # Budgets, expenses, reports
│   └── projects.py                    # Projects, tasks, comments
├── utils/decorators.py         # @roles_required RBAC decorator
├── templates/                   # Jinja2 + Bootstrap 5 templates
└── static/css/style.css          # App styling
```

## Switching to MySQL

By default the app uses **SQLite** (zero setup — a file `icms.db` is created
automatically). To use MySQL instead:

```bash
pip install PyMySQL
```

Then set the `DATABASE_URL` environment variable (or edit `config.py`):

```
DATABASE_URL=mysql+pymysql://username:password@localhost/icms
```

Create the `icms` database in MySQL first (`CREATE DATABASE icms;`), then run
`python seed.py` again to create tables and seed data.

## Role-Based Access Control

Every module has view-only access open to all logged-in users where sensible
(e.g. anyone can view the employee directory or sales pipeline), while
create/edit/delete actions are restricted by role using the `@roles_required`
decorator in `utils/decorators.py`. The `admin` role always has full access
to every module. Roles map to modules as follows:

- **HR Manager** → Employee Management, Attendance approvals/reports
- **Facility Manager** → Facility Management (requests, usage, vendors)
- **Sales Manager** → Sales targets & commissions (leads open to all)
- **Finance Manager** → Budgets & financial reports (expense entry open to all)
- **Project Manager** → Create/edit projects (tasks open to all project members)
- **Admin** → User & role management, plus everything above

## Notes & Next Steps

- File uploads for Documents are stored in `uploads/` (created automatically,
  git-ignored). Swap this for S3/cloud storage in production.
- Password hashing uses Werkzeug's `generate_password_hash` — no plaintext
  passwords are stored.
- This is a solid functional foundation; consider adding: email
  notifications, a proper Gantt chart view (e.g. via a JS library),
  CSV/PDF export for reports, and audit logging for compliance-sensitive
  modules (Risk, Finance).
