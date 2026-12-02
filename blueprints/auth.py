from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db
from models import User, ROLES, ROLE_LABELS
from utils.decorators import roles_required

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password) and user.is_active_user:
            login_user(user)
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/users")
@login_required
@roles_required("admin")
def user_list():
    users = User.query.order_by(User.username).all()
    return render_template("auth/users.html", users=users, roles=ROLES, role_labels=ROLE_LABELS)


@bp.route("/users/new", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def user_new():
    if request.method == "POST":
        user = User(
            username=request.form["username"].strip(),
            email=request.form["email"].strip(),
            full_name=request.form["full_name"].strip(),
            role=request.form["role"],
        )
        user.set_password(request.form.get("password") or "changeme123")
        db.session.add(user)
        db.session.commit()
        flash(f"User '{user.username}' created.", "success")
        return redirect(url_for("auth.user_list"))
    return render_template("auth/user_form.html", user=None, roles=ROLES, role_labels=ROLE_LABELS)


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required("admin")
def user_edit(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == "POST":
        user.username = request.form["username"].strip()
        user.email = request.form["email"].strip()
        user.full_name = request.form["full_name"].strip()
        user.role = request.form["role"]
        user.is_active_user = bool(request.form.get("is_active_user"))
        new_password = request.form.get("password")
        if new_password:
            user.set_password(new_password)
        db.session.commit()
        flash(f"User '{user.username}' updated.", "success")
        return redirect(url_for("auth.user_list"))
    return render_template("auth/user_form.html", user=user, roles=ROLES, role_labels=ROLE_LABELS)


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@roles_required("admin")
def user_delete(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete your own account.", "danger")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("User deleted.", "info")
    return redirect(url_for("auth.user_list"))
