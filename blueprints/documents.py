import os
import uuid
from flask import (Blueprint, render_template, redirect, url_for, flash,
                    request, current_app, send_from_directory, abort)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import Document, DocumentVersion, ROLES

bp = Blueprint("documents", __name__, url_prefix="/documents")

# Higher index = more restricted. A document's access_role is the MINIMUM
# role level required to view it.
ROLE_LEVEL = {r: i for i, r in enumerate(
    ["employee", "project_manager", "sales_manager", "facility_manager",
     "finance_manager", "hr_manager", "admin"]
)}


def _can_access(document):
    if current_user.role == "admin":
        return True
    return ROLE_LEVEL.get(current_user.role, 0) >= ROLE_LEVEL.get(document.access_role, 0)


def _save_upload(file_storage):
    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    ext = os.path.splitext(file_storage.filename)[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], stored_name)
    file_storage.save(path)
    return stored_name


@bp.route("/")
@login_required
def list_documents():
    all_docs = Document.query.order_by(Document.uploaded_at.desc()).all()
    documents = [d for d in all_docs if _can_access(d)]
    return render_template("documents/list.html", documents=documents)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def new_document():
    if request.method == "POST":
        file = request.files.get("file")
        stored_name, original_name = None, None
        if file and file.filename:
            original_name = secure_filename(file.filename)
            stored_name = _save_upload(file)

        doc = Document(
            title=request.form["title"].strip(),
            category=request.form.get("category", "").strip(),
            filename=stored_name,
            original_filename=original_name,
            access_role=request.form.get("access_role", "employee"),
            uploaded_by=current_user.full_name,
        )
        db.session.add(doc)
        db.session.commit()
        flash("Document uploaded.", "success")
        return redirect(url_for("documents.list_documents"))
    return render_template("documents/form.html", roles=ROLES)


@bp.route("/<int:doc_id>")
@login_required
def view_document(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if not _can_access(doc):
        abort(403)
    return render_template("documents/detail.html", document=doc)


@bp.route("/<int:doc_id>/new-version", methods=["POST"])
@login_required
def new_version(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if not _can_access(doc):
        abort(403)
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Please choose a file to upload as the new version.", "warning")
        return redirect(url_for("documents.view_document", doc_id=doc.id))

    # Archive current version
    archived = DocumentVersion(
        document_id=doc.id, version=doc.version,
        filename=doc.filename, uploaded_by=doc.uploaded_by, uploaded_at=doc.uploaded_at
    )
    db.session.add(archived)

    doc.filename = _save_upload(file)
    doc.original_filename = secure_filename(file.filename)
    doc.version += 1
    doc.uploaded_by = current_user.full_name
    db.session.commit()
    flash(f"New version (v{doc.version}) uploaded.", "success")
    return redirect(url_for("documents.view_document", doc_id=doc.id))


@bp.route("/<int:doc_id>/download")
@login_required
def download(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if not _can_access(doc):
        abort(403)
    if not doc.filename:
        flash("This document has no file attached.", "warning")
        return redirect(url_for("documents.view_document", doc_id=doc.id))
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], doc.filename,
                                download_name=doc.original_filename or doc.filename)


@bp.route("/<int:doc_id>/versions/<int:version_id>/download")
@login_required
def download_version(doc_id, version_id):
    doc = Document.query.get_or_404(doc_id)
    if not _can_access(doc):
        abort(403)
    ver = DocumentVersion.query.filter_by(id=version_id, document_id=doc.id).first_or_404()
    if not ver.filename:
        flash("This version has no file attached.", "warning")
        return redirect(url_for("documents.view_document", doc_id=doc.id))
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        ver.filename,
        download_name=f"v{ver.version}_{doc.original_filename or ver.filename}",
    )


@bp.route("/<int:doc_id>/delete", methods=["POST"])
@login_required
def delete_document(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if current_user.role != "admin" and current_user.full_name != doc.uploaded_by:
        abort(403)
    db.session.delete(doc)
    db.session.commit()
    flash("Document deleted.", "info")
    return redirect(url_for("documents.list_documents"))
