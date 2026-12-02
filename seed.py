"""
Seed the database with an admin account, one user per role, and a small
set of sample records so the app is immediately explorable.

Usage:
    python seed.py
"""
from datetime import date, timedelta
from app import create_app
from extensions import db
from models import (User, Employee, Vendor, Risk, Lead, Budget, Expense,
                     Project, Task, Document)

app = create_app()

with app.app_context():
    db.create_all()

    if User.query.filter_by(username="admin").first():
        print("Database already seeded. Delete icms.db to reseed.")
    else:
        users = [
            ("admin", "admin@icms.local", "Ada Admin", "admin"),
            ("hmanager", "hr@icms.local", "Hana HR", "hr_manager"),
            ("fmanager", "facility@icms.local", "Felix Facilities", "facility_manager"),
            ("smanager", "sales@icms.local", "Sam Sales", "sales_manager"),
            ("finmanager", "finance@icms.local", "Fiona Finance", "finance_manager"),
            ("pmanager", "pm@icms.local", "Percy Projects", "project_manager"),
            ("jdoe", "jdoe@icms.local", "Jane Doe", "employee"),
        ]
        created = {}
        for username, email, full_name, role in users:
            u = User(username=username, email=email, full_name=full_name, role=role)
            u.set_password("password123")
            db.session.add(u)
            created[username] = u
        db.session.commit()

        # Link Jane Doe to an employee profile
        emp = Employee(
            user_id=created["jdoe"].id,
            first_name="Jane", last_name="Doe", email="jdoe@icms.local",
            phone="555-0100", department="Operations", position="Analyst",
            skills="Excel, SQL, Reporting", date_joined=date.today() - timedelta(days=400),
        )
        db.session.add(emp)

        db.session.add(Vendor(
            name="BrightFix Maintenance", service_type="HVAC & Electrical",
            contact_email="contact@brightfix.example", contact_phone="555-0200",
            contract_start=date.today() - timedelta(days=100),
            contract_end=date.today() + timedelta(days=265),
        ))

        db.session.add(Risk(
            title="Server room cooling failure", category="operational",
            description="Aging HVAC unit in server room may fail under summer load.",
            likelihood="medium", impact="high", owner="Felix Facilities",
        ))

        db.session.add(Lead(
            name="Morgan Reyes", company="Northwind Traders",
            email="morgan@northwind.example", phone="555-0300",
            stage="qualified", value=25000, owner="Sam Sales",
        ))

        budget = Budget(department="Operations", period="2026-Q3", allocated_amount=50000)
        db.session.add(budget)
        db.session.flush()
        db.session.add(Expense(
            budget_id=budget.id, department="Operations", category="Software",
            amount=3200, date=date.today() - timedelta(days=10),
            description="Annual SaaS renewal", submitted_by="Fiona Finance",
        ))

        project = Project(
            name="Website Redesign", description="Refresh the corporate website.",
            manager="Percy Projects", start_date=date.today() - timedelta(days=20),
            end_date=date.today() + timedelta(days=40), status="in_progress",
        )
        db.session.add(project)
        db.session.flush()
        db.session.add(Task(
            project_id=project.id, name="Wireframe homepage",
            assigned_to="Jane Doe", due_date=date.today() + timedelta(days=5),
            priority="high", status="in_progress",
        ))
        db.session.add(Task(
            project_id=project.id, name="Draft content copy",
            assigned_to="Jane Doe", due_date=date.today() + timedelta(days=10),
            priority="medium", status="todo",
        ))

        db.session.add(Document(
            title="Employee Handbook 2026", category="HR Policy",
            access_role="employee", uploaded_by="Hana HR",
        ))

        db.session.commit()
        print("Seed data created.")
        print("\nLogin with any of these (password: password123):")
        for username, _, full_name, role in users:
            print(f"  {username:<12} {role:<18} {full_name}")
