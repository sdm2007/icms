from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import MaintenanceRequest, Vendor, FacilityUsageLog
from utils.decorators import roles_required

bp = Blueprint("facility", __name__, url_prefix="/facility")

MANAGE_ROLES = ("facility_manager",)


@bp.route("/")
@login_required
def list_requests():
    requests_ = MaintenanceRequest.query.order_by(MaintenanceRequest.created_at.desc()).all()
    return render_template("facility/requests.html", requests=requests_)


@bp.route("/requests/new", methods=["GET", "POST"])
@login_required
def new_request():
    vendors = Vendor.query.all()
    if request.method == "POST":
        req = MaintenanceRequest(
            requested_by=current_user.full_name,
            facility_area=request.form["facility_area"].strip(),
            description=request.form.get("description", "").strip(),
            priority=request.form.get("priority", "medium"),
        )
        db.session.add(req)
        db.session.commit()
        flash("Maintenance request submitted.", "success")
        return redirect(url_for("facility.list_requests"))
    return render_template("facility/request_form.html", vendors=vendors)


@bp.route("/requests/<int:req_id>/update", methods=["POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def update_request(req_id):
    req = MaintenanceRequest.query.get_or_404(req_id)
    req.status = request.form.get("status", req.status)
    vendor_id = request.form.get("vendor_id")
    req.vendor_id = int(vendor_id) if vendor_id else None
    if req.status == "resolved" and not req.resolved_at:
        req.resolved_at = datetime.utcnow()
    db.session.commit()
    flash("Maintenance request updated.", "success")
    return redirect(url_for("facility.list_requests"))


@bp.route("/usage")
@login_required
def usage_analytics():
    logs = FacilityUsageLog.query.order_by(FacilityUsageLog.usage_date.desc()).all()
    totals = {}
    for log in logs:
        totals[log.space_name] = totals.get(log.space_name, 0) + (log.hours_used or 0)
    return render_template("facility/usage.html", logs=logs, totals=totals)


@bp.route("/usage/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_usage_log():
    if request.method == "POST":
        log = FacilityUsageLog(
            space_name=request.form["space_name"].strip(),
            used_by=request.form.get("used_by", "").strip(),
            usage_date=datetime.strptime(request.form["usage_date"], "%Y-%m-%d")
            if request.form.get("usage_date") else datetime.utcnow(),
            hours_used=float(request.form.get("hours_used") or 0),
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(log)
        db.session.commit()
        flash("Usage log recorded.", "success")
        return redirect(url_for("facility.usage_analytics"))
    return render_template("facility/usage_form.html")


@bp.route("/vendors")
@login_required
def vendor_list():
    vendors = Vendor.query.order_by(Vendor.name).all()
    return render_template("facility/vendors.html", vendors=vendors)


@bp.route("/vendors/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_vendor():
    if request.method == "POST":
        vendor = Vendor(
            name=request.form["name"].strip(),
            service_type=request.form.get("service_type", "").strip(),
            contact_email=request.form.get("contact_email", "").strip(),
            contact_phone=request.form.get("contact_phone", "").strip(),
            contract_start=datetime.strptime(request.form["contract_start"], "%Y-%m-%d")
            if request.form.get("contract_start") else None,
            contract_end=datetime.strptime(request.form["contract_end"], "%Y-%m-%d")
            if request.form.get("contract_end") else None,
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(vendor)
        db.session.commit()
        flash(f"Vendor '{vendor.name}' added.", "success")
        return redirect(url_for("facility.vendor_list"))
    return render_template("facility/vendor_form.html")


@bp.route("/vendors/<int:vendor_id>/delete", methods=["POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def delete_vendor(vendor_id):
    vendor = Vendor.query.get_or_404(vendor_id)
    db.session.delete(vendor)
    db.session.commit()
    flash("Vendor removed.", "info")
    return redirect(url_for("facility.vendor_list"))
