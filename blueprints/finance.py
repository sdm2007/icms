from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Budget, Expense
from utils.decorators import roles_required

bp = Blueprint("finance", __name__, url_prefix="/finance")

MANAGE_ROLES = ("finance_manager",)


@bp.route("/")
@login_required
@roles_required(*MANAGE_ROLES)
def budget_list():
    budgets = Budget.query.order_by(Budget.period.desc()).all()
    return render_template("finance/budgets.html", budgets=budgets)


@bp.route("/budgets/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_budget():
    if request.method == "POST":
        budget = Budget(
            department=request.form["department"].strip(),
            period=request.form["period"].strip(),
            allocated_amount=float(request.form.get("allocated_amount") or 0),
        )
        db.session.add(budget)
        db.session.commit()
        flash("Budget created.", "success")
        return redirect(url_for("finance.budget_list"))
    return render_template("finance/budget_form.html")


@bp.route("/budgets/<int:budget_id>")
@login_required
@roles_required(*MANAGE_ROLES)
def view_budget(budget_id):
    budget = Budget.query.get_or_404(budget_id)
    return render_template("finance/budget_detail.html", budget=budget)


@bp.route("/expenses")
@login_required
@roles_required(*MANAGE_ROLES)
def expense_list():
    expenses = Expense.query.order_by(Expense.date.desc()).all()
    return render_template("finance/expenses.html", expenses=expenses)


@bp.route("/expenses/new", methods=["GET", "POST"])
@login_required
def new_expense():
    budgets = Budget.query.all()
    if request.method == "POST":
        budget_id = request.form.get("budget_id")
        expense = Expense(
            budget_id=int(budget_id) if budget_id else None,
            department=request.form["department"].strip(),
            category=request.form.get("category", "").strip(),
            amount=float(request.form.get("amount") or 0),
            date=datetime.strptime(request.form["date"], "%Y-%m-%d")
            if request.form.get("date") else datetime.utcnow(),
            description=request.form.get("description", "").strip(),
            submitted_by=current_user.full_name,
        )
        db.session.add(expense)
        db.session.commit()
        flash("Expense recorded.", "success")
        if current_user.has_role(*MANAGE_ROLES):
            return redirect(url_for("finance.expense_list"))
        return redirect(url_for("dashboard.index"))
    return render_template("finance/expense_form.html", budgets=budgets)


@bp.route("/reports")
@login_required
@roles_required(*MANAGE_ROLES)
def reports():
    budgets = Budget.query.all()
    by_department = {}
    for b in budgets:
        d = by_department.setdefault(b.department, {"allocated": 0, "spent": 0})
        d["allocated"] += b.allocated_amount
        d["spent"] += b.spent_amount
    return render_template("finance/reports.html", budgets=budgets, by_department=by_department)
