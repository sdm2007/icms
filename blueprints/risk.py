from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Risk, Incident
from utils.decorators import roles_required

bp = Blueprint("risk", __name__, url_prefix="/risk")

MANAGE_ROLES = ("hr_manager", "facility_manager", "sales_manager", "finance_manager", "project_manager")


@bp.route("/")
@login_required
def list_risks():
    risks = Risk.query.order_by(Risk.created_at.desc()).all()
    return render_template("risk/list.html", risks=risks)


@bp.route("/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_risk():
    if request.method == "POST":
        risk = Risk(
            title=request.form["title"].strip(),
            description=request.form.get("description", "").strip(),
            category=request.form.get("category", "").strip(),
            likelihood=request.form.get("likelihood", "medium"),
            impact=request.form.get("impact", "medium"),
            owner=request.form.get("owner", current_user.full_name).strip(),
        )
        db.session.add(risk)
        db.session.commit()
        flash("Risk logged.", "success")
        return redirect(url_for("risk.list_risks"))
    return render_template("risk/form.html")


@bp.route("/<int:risk_id>")
@login_required
def view_risk(risk_id):
    risk = Risk.query.get_or_404(risk_id)
    return render_template("risk/detail.html", risk=risk)


@bp.route("/<int:risk_id>/status", methods=["POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def update_status(risk_id):
    risk = Risk.query.get_or_404(risk_id)
    risk.status = request.form.get("status", risk.status)
    db.session.commit()
    flash("Risk status updated.", "success")
    return redirect(url_for("risk.view_risk", risk_id=risk.id))


@bp.route("/incidents")
@login_required
def incident_list():
    incidents = Incident.query.order_by(Incident.date_reported.desc()).all()
    return render_template("risk/incidents.html", incidents=incidents)


@bp.route("/incidents/new", methods=["GET", "POST"])
@login_required
def new_incident():
    risks = Risk.query.all()
    if request.method == "POST":
        risk_id = request.form.get("risk_id")
        incident = Incident(
            title=request.form["title"].strip(),
            description=request.form.get("description", "").strip(),
            risk_id=int(risk_id) if risk_id else None,
            reported_by=current_user.full_name,
        )
        db.session.add(incident)
        db.session.commit()
        flash("Incident reported.", "success")
        return redirect(url_for("risk.incident_list"))
    return render_template("risk/incident_form.html", risks=risks)


@bp.route("/incidents/<int:incident_id>/status", methods=["POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def update_incident_status(incident_id):
    incident = Incident.query.get_or_404(incident_id)
    incident.status = request.form.get("status", incident.status)
    db.session.commit()
    flash("Incident status updated.", "success")
    return redirect(url_for("risk.incident_list"))


@bp.route("/reports")
@login_required
@roles_required(*MANAGE_ROLES)
def reports():
    risks = Risk.query.all()
    incidents = Incident.query.all()

    risk_by_status = {"open": 0, "mitigated": 0, "closed": 0}
    risk_by_severity = {"high": 0, "medium": 0, "low": 0}
    risk_by_category = {}
    for r in risks:
        risk_by_status[r.status] = risk_by_status.get(r.status, 0) + 1
        cat = r.category or "Uncategorized"
        risk_by_category[cat] = risk_by_category.get(cat, 0) + 1
        if r.risk_score >= 6:
            risk_by_severity["high"] += 1
        elif r.risk_score >= 3:
            risk_by_severity["medium"] += 1
        else:
            risk_by_severity["low"] += 1

    incident_by_status = {"open": 0, "investigating": 0, "resolved": 0}
    for inc in incidents:
        incident_by_status[inc.status] = incident_by_status.get(inc.status, 0) + 1

    return render_template(
        "risk/reports.html",
        risks=risks,
        incidents=incidents,
        risk_by_status=risk_by_status,
        risk_by_severity=risk_by_severity,
        risk_by_category=risk_by_category,
        incident_by_status=incident_by_status,
    )
