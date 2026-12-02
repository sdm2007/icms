from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Lead, SalesTarget, Commission
from utils.decorators import roles_required

bp = Blueprint("sales", __name__, url_prefix="/sales")

MANAGE_ROLES = ("sales_manager",)
STAGES = ["new", "contacted", "qualified", "proposal", "won", "lost"]


@bp.route("/")
@login_required
@roles_required(*MANAGE_ROLES)
def pipeline():
    leads = Lead.query.order_by(Lead.created_at.desc()).all()
    grouped = {stage: [l for l in leads if l.stage == stage] for stage in STAGES}
    return render_template("sales/pipeline.html", grouped=grouped, stages=STAGES)


@bp.route("/leads/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_lead():
    if request.method == "POST":
        lead = Lead(
            name=request.form["name"].strip(),
            company=request.form.get("company", "").strip(),
            email=request.form.get("email", "").strip(),
            phone=request.form.get("phone", "").strip(),
            value=float(request.form.get("value") or 0),
            owner=request.form.get("owner", current_user.full_name).strip(),
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(lead)
        db.session.commit()
        flash("Lead added to pipeline.", "success")
        return redirect(url_for("sales.pipeline"))
    return render_template("sales/lead_form.html")


@bp.route("/leads/<int:lead_id>/stage", methods=["POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def update_lead_stage(lead_id):
    lead = Lead.query.get_or_404(lead_id)
    lead.stage = request.form.get("stage", lead.stage)
    db.session.commit()
    flash(f"Lead moved to '{lead.stage}'.", "success")
    return redirect(url_for("sales.pipeline"))


@bp.route("/leads/<int:lead_id>/delete", methods=["POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def delete_lead(lead_id):
    lead = Lead.query.get_or_404(lead_id)
    db.session.delete(lead)
    db.session.commit()
    flash("Lead removed.", "info")
    return redirect(url_for("sales.pipeline"))


@bp.route("/performance")
@login_required
@roles_required(*MANAGE_ROLES)
def performance():
    targets = SalesTarget.query.all()
    commissions = Commission.query.order_by(Commission.period.desc()).all()
    return render_template("sales/performance.html", targets=targets, commissions=commissions)


@bp.route("/targets/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_target():
    if request.method == "POST":
        target = SalesTarget(
            salesperson=request.form["salesperson"].strip(),
            period=request.form["period"].strip(),
            target_amount=float(request.form.get("target_amount") or 0),
            achieved_amount=float(request.form.get("achieved_amount") or 0),
        )
        db.session.add(target)
        db.session.commit()
        flash("Sales target set.", "success")
        return redirect(url_for("sales.performance"))
    return render_template("sales/target_form.html")


@bp.route("/commissions/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_commission():
    if request.method == "POST":
        sale_amount = float(request.form.get("sale_amount") or 0)
        rate = float(request.form.get("commission_rate") or 0.05)
        commission = Commission(
            salesperson=request.form["salesperson"].strip(),
            period=request.form["period"].strip(),
            sale_amount=sale_amount,
            commission_rate=rate,
            commission_amount=round(sale_amount * rate, 2),
        )
        db.session.add(commission)
        db.session.commit()
        flash("Commission calculated and recorded.", "success")
        return redirect(url_for("sales.performance"))
    return render_template