from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Attendance, LeaveRequest, Employee
from utils.decorators import roles_required

bp = Blueprint("attendance", __name__, url_prefix="/attendance")


def _current_employee():
    """Resolve the Employee record linked to the logged-in user, if any."""
    return Employee.query.filter_by(user_id=current_user.id).first()


@bp.route("/")
@login_required
def list_attendance():
    records = Attendance.query.order_by(Attendance.date.desc()).limit(200).all()
    return render_template("attendance/list.html", records=records)


@bp.route("/clock-in", methods=["POST"])
@login_required
def clock_in():
    emp = _current_employee()
    if not emp:
        flash("No employee profile is linked to your account.", "danger")
        return redirect(url_for("attendance.list_attendance"))

    today = date.today()
    existing = Attendance.query.filter_by(
        employee_id=emp.id, date=today, clock_out=None
    ).first()
    if existing and existing.clock_in:
        flash("You are already clocked in.", "warning")
    else:
        record = Attendance(employee_id=emp.id, date=today, clock_in=datetime.utcnow())
        db.session.add(record)
        db.session.commit()
        flash("Clocked in successfully.", "success")
    return redirect(url_for("attendance.list_attendance"))


@bp.route("/clock-out", methods=["POST"])
@login_required
def clock_out():
    emp = _current_employee()
    if not emp:
        flash("No employee profile is linked to your account.", "danger")
        return redirect(url_for("attendance.list_attendance"))

    today = date.today()
    record = (
        Attendance.query.filter_by(employee_id=emp.id, date=today, clock_out=None)
        .order_by(Attendance.clock_in.desc())
        .first()
    )
    if not record:
        flash("No active clock-in found for today.", "warning")
    else:
        record.clock_out = datetime.utcnow()
        db.session.commit()
        flash("Clocked out successfully.", "success")
    return redirect(url_for("attendance.list_attendance"))


@bp.route("/leave")
@login_required
def leave_list():
    requests_ = LeaveRequest.query.order_by(LeaveRequest.requested_at.desc()).all()
    return render_template("attendance/leave_list.html", requests=requests_)


@bp.route("/leave/new", methods=["GET", "POST"])
@login_required
def leave_new():
    emp = _current_employee()
    employees = Employee.query.order_by(Employee.last_name).all()
    if request.method == "POST":
        employee_id = request.form.get("employee_id") or (emp.id if emp else None)
        if not employee_id:
            flash("No employee selected for this leave request.", "danger")
            return redirect(url_for("attendance.leave_list"))
        leave = LeaveRequest(
            employee_id=employee_id,
            leave_type=request.form["leave_type"],
            start_date=datetime.strptime(request.form["start_date"], "%Y-%m-%d"),
            end_date=datetime.strptime(request.form["end_date"], "%Y-%m-%d"),
            reason=request.form.get("reason", "").strip(),
        )
        db.session.add(leave)
        db.session.commit()
        flash("Leave request submitted.", "success")
        return redirect(url_for("attendance.leave_list"))
    return render_template("attendance/leave_form.html", employees=employees, current_emp=emp)


@bp.route("/leave/<int:leave_id>/<action>", methods=["POST"])
@login_required
@roles_required("hr_manager")
def leave_action(leave_id, action):
    leave = LeaveRequest.query.get_or_404(leave_id)
    if action == "approve":
        leave.status = "approved"
        flash("Leave request approved.", "success")
    elif action == "reject":
        leave.status = "rejected"
        flash("Leave request rejected.", "info")
    db.session.commit()
    return redirect(url_for("attendance.leave_list"))


@bp.route("/reports")
@login_required
@roles_required("hr_manager")
def reports():
    employees = Employee.query.all()
    summary = []
    for emp in employees:
        total_records = len(emp.attendances)
        total_hours = sum(a.hours_worked or 0 for a in emp.attendances)
        approved_leave_days = sum(
            (lr.end_date - lr.start_date).days + 1
            for lr in emp.leave_requests if lr.status == "approved"
        )
        summary.append({
            "employee": emp,
            "days_logged": total_records,
            "total_hours": round(total_hours, 1),
            "approved_leave_days": approved_leave_days,
        })
    return render_template("attendance/reports.html", summary=summary)
