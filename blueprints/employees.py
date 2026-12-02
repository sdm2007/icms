from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required

from extensions import db
from models import Employee, PerformanceAppraisal, User
from utils.decorators import roles_required

bp = Blueprint("employees", __name__, url_prefix="/employees")

EDIT_ROLES = ("hr_manager",)


@bp.route("/")
@login_required
def list_employees():
    q = request.args.get("q", "").strip()
    query = Employee.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Employee.first_name.ilike(like)) |
            (Employee.last_name.ilike(like)) |
            (Employee.department.ilike(like)) |
            (Employee.email.ilike(like))
        )
    employees = query.order_by(Employee.last_name).all()
    return render_template("employees/list.html", employees=employees, q=q)


@bp.route("/new", methods=["GET", "POST"])
@login_required
@roles_required(*EDIT_ROLES)
def new_employee():
    users = User.query.order_by(User.username).all()
    if request.method == "POST":
        user_id = request.form.get("user_id")
        emp = Employee(
            user_id=int(user_id) if user_id else None,
            first_name=request.form["first_name"].strip(),
            last_name=request.form["last_name"].strip(),
            email=request.form["email"].strip(),
            phone=request.form.get("phone", "").strip(),
            department=request.form.get("department", "").strip(),
            position=request.form.get("position", "").strip(),
            skills=request.form.get("skills", "").strip(),
            date_joined=datetime.strptime(request.form["date_joined"], "%Y-%m-%d")
            if request.form.get("date_joined") else datetime.utcnow(),
            status=request.form.get("status", "active"),
        )
        db.session.add(emp)
        db.session.commit()
        flash(f"Employee '{emp.full_name}' added.", "success")
        return redirect(url_for("employees.list_employees"))
    return render_template("employees/form.html", employee=None, users=users)


@bp.route("/<int:emp_id>")
@login_required
def view_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    return render_template("employees/detail.html", employee=employee)


@bp.route("/<int:emp_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required(*EDIT_ROLES)
def edit_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    users = User.query.order_by(User.username).all()
    if request.method == "POST":
        user_id = request.form.get("user_id")
        employee.user_id = int(user_id) if user_id else None
        employee.first_name = request.form["first_name"].strip()
        employee.last_name = request.form["last_name"].strip()
        employee.email = request.form["email"].strip()
        employee.phone = request.form.get("phone", "").strip()
        employee.department = request.form.get("department", "").strip()
        employee.position = request.form.get("position", "").strip()
        employee.skills = request.form.get("skills", "").strip()
        employee.status = request.form.get("status", "active")
        db.session.commit()
        flash("Employee profile updated.", "success")
        return redirect(url_for("employees.view_employee", emp_id=employee.id))
    return render_template("employees/form.html", employee=employee, users=users)


@bp.route("/<int:emp_id>/delete", methods=["POST"])
@login_required
@roles_required(*EDIT_ROLES)
def delete_employee(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    db.session.delete(employee)
    db.session.commit()
    flash("Employee record deleted.", "info")
    return redirect(url_for("employees.list_employees"))


@bp.route("/<int:emp_id>/appraisals/new", methods=["GET", "POST"])
@login_required
@roles_required(*EDIT_ROLES)
def new_appraisal(emp_id):
    employee = Employee.query.get_or_404(emp_id)
    if request.method == "POST":
        appraisal = PerformanceAppraisal(
            employee_id=employee.id,
            reviewer=request.form["reviewer"].strip(),
            review_date=datetime.strptime(request.form["review_date"], "%Y-%m-%d")
            if request.form.get("review_date") else datetime.utcnow(),
            score=float(request.form.get("score") or 0),
            comments=request.form.get("comments", "").strip(),
        )
        db.session.add(appraisal)
        db.session.commit()
        flash("Appraisal recorded.", "success")
        return redirect(url_for("employees.view_employee", emp_id=employee.id))
    return render_template("employees/appraisal_form.html", employee=employee)
