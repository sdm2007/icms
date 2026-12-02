import os
import uuid
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, redirect, url_for, flash,
                    request, current_app, send_from_directory, abort)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import Project, Task, TaskComment, ProjectFile
from utils.decorators import roles_required

bp = Blueprint("projects", __name__, url_prefix="/projects")

MANAGE_ROLES = ("project_manager",)


@bp.route("/")
@login_required
def list_projects():
    projects = Project.query.order_by(Project.start_date.desc()).all()
    return render_template("projects/list.html", projects=projects)


@bp.route("/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_project():
    if request.method == "POST":
        project = Project(
            name=request.form["name"].strip(),
            description=request.form.get("description", "").strip(),
            manager=request.form.get("manager", current_user.full_name).strip(),
            start_date=datetime.strptime(request.form["start_date"], "%Y-%m-%d")
            if request.form.get("start_date") else None,
            end_date=datetime.strptime(request.form["end_date"], "%Y-%m-%d")
            if request.form.get("end_date") else None,
            status=request.form.get("status", "planning"),
        )
        db.session.add(project)
        db.session.commit()
        flash(f"Project '{project.name}' created.", "success")
        return redirect(url_for("projects.view_project", project_id=project.id))
    return render_template("projects/form.html", project=None)


@bp.route("/<int:project_id>")
@login_required
def view_project(project_id):
    project = Project.query.get_or_404(project_id)
    # Build Gantt chart timeline items
    dates = [d for d in [project.start_date, project.end_date] if d]
    for t in project.tasks:
        if t.due_date:
            dates.append(t.due_date)
    gantt_items = []
    timeline_start = min(dates) if dates else None
    timeline_end = max(dates) if dates else None
    if timeline_start and timeline_end and timeline_end <= timeline_start:
        timeline_end = timeline_start + timedelta(days=7)

    if timeline_start and timeline_end:
        total_days = max((timeline_end - timeline_start).days, 1)
        sorted_tasks = sorted(project.tasks, key=lambda t: (t.due_date or timeline_end, t.id))
        prev_end = timeline_start
        for t in sorted_tasks:
            t_end = t.due_date or timeline_end
            t_start = min(prev_end, t_end)
            if t_start < timeline_start:
                t_start = timeline_start
            offset_pct = round(((t_start - timeline_start).days / total_days) * 100, 1)
            span_days = max((t_end - t_start).days, 1)
            width_pct = round(min((span_days / total_days) * 100, 100 - offset_pct), 1)
            width_pct = max(width_pct, 4.0)
            gantt_items.append({
                "task": t,
                "start": t_start,
                "end": t_end,
                "offset_pct": offset_pct,
                "width_pct": width_pct,
            })
            prev_end = t_end

    return render_template(
        "projects/detail.html",
        project=project,
        gantt_items=gantt_items,
        timeline_start=timeline_start,
        timeline_end=timeline_end,
    )


@bp.route("/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def edit_project(project_id):
    project = Project.query.get_or_404(project_id)
    if request.method == "POST":
        project.name = request.form["name"].strip()
        project.description = request.form.get("description", "").strip()
        project.manager = request.form.get("manager", "").strip()
        project.status = request.form.get("status", project.status)
        if request.form.get("start_date"):
            project.start_date = datetime.strptime(request.form["start_date"], "%Y-%m-%d")
        if request.form.get("end_date"):
            project.end_date = datetime.strptime(request.form["end_date"], "%Y-%m-%d")
        db.session.commit()
        flash("Project updated.", "success")
        return redirect(url_for("projects.view_project", project_id=project.id))
    return render_template("projects/form.html", project=project)


@bp.route("/<int:project_id>/tasks/new", methods=["GET", "POST"])
@login_required
@roles_required(*MANAGE_ROLES)
def new_task(project_id):
    project = Project.query.get_or_404(project_id)
    if request.method == "POST":
        task = Task(
            project_id=project.id,
            name=request.form["name"].strip(),
            description=request.form.get("description", "").strip(),
            assigned_to=request.form.get("assigned_to", "").strip(),
            due_date=datetime.strptime(request.form["due_date"], "%Y-%m-%d")
            if request.form.get("due_date") else None,
            priority=request.form.get("priority", "medium"),
        )
        db.session.add(task)
        db.session.commit()
        flash("Task added.", "success")
        return redirect(url_for("projects.view_project", project_id=project.id))
    return render_template("projects/task_form.html", project=project)


@bp.route("/tasks/<int:task_id>/status", methods=["POST"])
@login_required
def update_task_status(task_id):
    task = Task.query.get_or_404(task_id)
    task.status = request.form.get("status", task.status)
    db.session.commit()
    flash("Task status updated.", "success")
    return redirect(url_for("projects.view_project", project_id=task.project_id))


@bp.route("/tasks/<int:task_id>/comment", methods=["POST"])
@login_required
def add_comment(task_id):
    task = Task.query.get_or_404(task_id)
    body = request.form.get("body", "").strip()
    if body:
        comment = TaskComment(task_id=task.id, author=current_user.full_name, body=body)
        db.session.add(comment)
        db.session.commit()
        flash("Comment added.", "success")
    return redirect(url_for("projects.view_project", project_id=task.project_id))


@bp.route("/<int:project_id>/files/upload", methods=["POST"])
@login_required
def upload_file(project_id):
    project = Project.query.get_or_404(project_id)
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Please choose a file to upload.", "warning")
        return redirect(url_for("projects.view_project", project_id=project.id))

    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    original_name = secure_filename(file.filename)
    ext = os.path.splitext(original_name)[1]
    stored_name = f"proj_{uuid.uuid4().hex}{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], stored_name))

    task_id = request.form.get("task_id")
    pf = ProjectFile(
        project_id=project.id,
        task_id=int(task_id) if task_id else None,
        filename=stored_name,
        original_filename=original_name,
        uploaded_by=current_user.full_name,
    )
    db.session.add(pf)
    db.session.commit()
    flash("File shared with project.", "success")
    return redirect(url_for("projects.view_project", project_id=project.id))


@bp.route("/files/<int:file_id>/download")
@login_required
def download_file(file_id):
    pf = ProjectFile.query.get_or_404(file_id)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        pf.filename,
        download_name=pf.original_filename,
    )


@bp.route("/files/<int:file_id>/delete", methods=["POST"])
@login_required
def delete_file(file_id):
    pf = ProjectFile.query.get_or_404(file_id)
    if current_user.role not in ("admin", "project_manager") and current_user.full_name != pf.uploaded_by:
        abort(403)
    project_id = pf.project_id
    db.session.delete(pf)
    db.session.commit()
    flash("File removed.", "info")
    return redirect(url_for("projects.view_project", project_id=project_id))
