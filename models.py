from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db

# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------
ROLES = ["admin", "hr_manager", "facility_manager", "sales_manager",
          "finance_manager", "project_manager", "employee"]

ROLE_LABELS = {
    "admin": "Administrator",
    "hr_manager": "HR Manager",
    "facility_manager": "Facility Manager",
    "sales_manager": "Sales Manager",
    "finance_manager": "Finance Manager",
    "project_manager": "Project Manager",
    "employee": "Employee",
}


# ---------------------------------------------------------------------------
# Auth / Users
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="employee")
    is_active_user = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    employee_profile = db.relationship("Employee", backref="user", uselist=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def has_role(self, *roles):
        return self.role in roles or self.role == "admin"

    @property
    def role_label(self):
        return ROLE_LABELS.get(self.role, self.role)

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


# ---------------------------------------------------------------------------
# 1. Employee Management
# ---------------------------------------------------------------------------
class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(30))
    department = db.Column(db.String(80))
    position = db.Column(db.String(80))
    skills = db.Column(db.Text)
    date_joined = db.Column(db.Date, default=datetime.utcnow)
    status = db.Column(db.String(20), default="active")  # active, on_leave, terminated

    appraisals = db.relationship("PerformanceAppraisal", backref="employee",
                                  cascade="all, delete-orphan")
    attendances = db.relationship("Attendance", backref="employee",
                                   cascade="all, delete-orphan")
    leave_requests = db.relationship("LeaveRequest", backref="employee",
                                      cascade="all, delete-orphan")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class PerformanceAppraisal(db.Model):
    __tablename__ = "performance_appraisals"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    reviewer = db.Column(db.String(120))
    review_date = db.Column(db.Date, default=datetime.utcnow)
    score = db.Column(db.Float)  # e.g. 0-100
    comments = db.Column(db.Text)


# ---------------------------------------------------------------------------
# 2. Time and Attendance Management
# ---------------------------------------------------------------------------
class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow)
    clock_in = db.Column(db.DateTime)
    clock_out = db.Column(db.DateTime)

    @property
    def hours_worked(self):
        if self.clock_in and self.clock_out:
            delta = self.clock_out - self.clock_in
            return round(delta.total_seconds() / 3600, 2)
        return None


class LeaveRequest(db.Model):
    __tablename__ = "leave_requests"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    leave_type = db.Column(db.String(40))  # sick, vacation, personal, etc.
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")  # pending, approved, rejected
    requested_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# 3. Document Management
# ---------------------------------------------------------------------------
class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(80))
    filename = db.Column(db.String(300))  # stored filename on disk
    original_filename = db.Column(db.String(300))
    version = db.Column(db.Integer, default=1)
    access_role = db.Column(db.String(30), default="employee")  # min role required to view
    uploaded_by = db.Column(db.String(120))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    versions = db.relationship("DocumentVersion", backref="document",
                                cascade="all, delete-orphan")


class DocumentVersion(db.Model):
    __tablename__ = "document_versions"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=False)
    version = db.Column(db.Integer)
    filename = db.Column(db.String(300))
    uploaded_by = db.Column(db.String(120))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# 4. Facility Management
# ---------------------------------------------------------------------------
class MaintenanceRequest(db.Model):
    __tablename__ = "maintenance_requests"

    id = db.Column(db.Integer, primary_key=True)
    requested_by = db.Column(db.String(120))
    facility_area = db.Column(db.String(120))
    description = db.Column(db.Text)
    priority = db.Column(db.String(20), default="medium")  # low, medium, high, urgent
    status = db.Column(db.String(20), default="open")  # open, in_progress, resolved, closed
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendors.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)


class FacilityUsageLog(db.Model):
    __tablename__ = "facility_usage_logs"

    id = db.Column(db.Integer, primary_key=True)
    space_name = db.Column(db.String(120))
    used_by = db.Column(db.String(120))
    usage_date = db.Column(db.Date, default=datetime.utcnow)
    hours_used = db.Column(db.Float, default=0)
    notes = db.Column(db.Text)


class Vendor(db.Model):
    __tablename__ = "vendors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    service_type = db.Column(db.String(120))
    contact_email = db.Column(db.String(120))
    contact_phone = db.Column(db.String(30))
    contract_start = db.Column(db.Date)
    contract_end = db.Column(db.Date)
    notes = db.Column(db.Text)

    requests = db.relationship("MaintenanceRequest", backref="vendor")


# ---------------------------------------------------------------------------
# 5. Risk Management
# ---------------------------------------------------------------------------
class Risk(db.Model):
    __tablename__ = "risks"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(80))  # financial, operational, legal, safety, etc.
    likelihood = db.Column(db.String(20), default="medium")  # low, medium, high
    impact = db.Column(db.String(20), default="medium")  # low, medium, high
    status = db.Column(db.String(20), default="open")  # open, mitigated, closed
    owner = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    incidents = db.relationship("Incident", backref="risk")

    @property
    def risk_score(self):
        scale = {"low": 1, "medium": 2, "high": 3}
        return scale.get(self.likelihood, 2) * scale.get(self.impact, 2)


class Incident(db.Model):
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    risk_id = db.Column(db.Integer, db.ForeignKey("risks.id"), nullable=True)
    reported_by = db.Column(db.String(120))
    date_reported = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default="open")  # open, investigating, resolved


# ---------------------------------------------------------------------------
# 6. Sales Management
# ---------------------------------------------------------------------------
class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    company = db.Column(db.String(150))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    stage = db.Column(db.String(30), default="new")
    # new -> contacted -> qualified -> proposal -> won / lost
    value = db.Column(db.Float, default=0)
    owner = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)


class SalesTarget(db.Model):
    __tablename__ = "sales_targets"

    id = db.Column(db.Integer, primary_key=True)
    salesperson = db.Column(db.String(120), nullable=False)
    period = db.Column(db.String(20))  # e.g. "2026-Q3"
    target_amount = db.Column(db.Float, default=0)
    achieved_amount = db.Column(db.Float, default=0)

    @property
    def attainment_pct(self):
        if self.target_amount:
            return round((self.achieved_amount / self.target_amount) * 100, 1)
        return 0


class Commission(db.Model):
    __tablename__ = "commissions"

    id = db.Column(db.Integer, primary_key=True)
    salesperson = db.Column(db.String(120), nullable=False)
    period = db.Column(db.String(20))
    sale_amount = db.Column(db.Float, default=0)
    commission_rate = db.Column(db.Float, default=0.05)  # 5% default
    commission_amount = db.Column(db.Float, default=0)


# ---------------------------------------------------------------------------
# 7. Financial Management
# ---------------------------------------------------------------------------
class Budget(db.Model):
    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(120), nullable=False)
    period = db.Column(db.String(20))
    allocated_amount = db.Column(db.Float, default=0)

    expenses = db.relationship("Expense", backref="budget")

    @property
    def spent_amount(self):
        return sum(e.amount for e in self.expenses)

    @property
    def remaining_amount(self):
        return self.allocated_amount - self.spent_amount


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    budget_id = db.Column(db.Integer, db.ForeignKey("budgets.id"), nullable=True)
    department = db.Column(db.String(120))
    category = db.Column(db.String(80))
    amount = db.Column(db.Float, default=0)
    date = db.Column(db.Date, default=datetime.utcnow)
    description = db.Column(db.Text)
    submitted_by = db.Column(db.String(120))


# ---------------------------------------------------------------------------
# 8. Project Management
# ---------------------------------------------------------------------------
class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    manager = db.Column(db.String(120))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="planning")
    # planning, in_progress, on_hold, completed, cancelled

    tasks = db.relationship("Task", backref="project", cascade="all, delete-orphan")
    files = db.relationship("ProjectFile", backref="project", cascade="all, delete-orphan")

    @property
    def progress_pct(self):
        if not self.tasks:
            return 0
        done = sum(1 for t in self.tasks if t.status == "done")
        return round((done / len(self.tasks)) * 100)


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    assigned_to = db.Column(db.String(120))
    due_date = db.Column(db.Date)
    priority = db.Column(db.String(20), default="medium")
    status = db.Column(db.String(20), default="todo")  # todo, in_progress, done

    comments = db.relationship("TaskComment", backref="task", cascade="all, delete-orphan")
    files = db.relationship("ProjectFile", backref="task", cascade="all, delete-orphan")


class ProjectFile(db.Model):
    __tablename__ = "project_files"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id"), nullable=True)
    filename = db.Column(db.String(300), nullable=False)
    original_filename = db.Column(db.String(300), nullable=False)
    uploaded_by = db.Column(db.String(120))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)


class TaskComment(db.Model):
    __tablename__ = "task_comments"

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey("tasks.id"), nullable=False)
    author = db.Column(db.String(120))
    body = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
