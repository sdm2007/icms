from flask import Blueprint, render_template
from flask_login import login_required, current_user

from models import (Employee, LeaveRequest, MaintenanceRequest, Risk, Incident,
                     Lead, Budget, Project, Task, Document)

bp = Blueprint("dashboard", __name__, url_prefix="/")


@bp.route("/")
@login_required
def index():
    stats = {
        "employee_count": Employee.query.filter_by(status="active").count(),
        "pending_leave": LeaveRequest.query.filter_by(status="pending").count(),
        "open_maintenance": MaintenanceRequest.query.filter(
            MaintenanceRequest.status.in_(["open", "in_progress"])).count(),
        "open_risks": Risk.query.filter_by(status="open").count(),
        "open_incidents": Incident.query.filter_by(status="open").count(),
        "open_leads": Lead.query.filter(Lead.stage.notin_(["won", "lost"])).count(),
        "total_budget": sum(b.allocated_amount for b in Budget.query.all()),
        "total_spent": sum(b.spent_amount for b in Budget.query.all()),
        "active_projects": Project.query.filter(
            Project.status.in_(["planning", "in_progress"])).count(),
        "open_tasks": Task.query.filter(Task.status != "done").count(),
        "document_count": Document.query.count(),
    }
    return render_template("dashboard.html", stats=stats)
