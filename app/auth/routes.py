from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.auth.forms import LoginForm, ProfileForm, RegisterForm
from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_MEMBER, ROLE_PM, User, VALID_ROLES
from app.utils import role_required, sync_deadline_notifications

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.username.data.strip()
        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier.lower())
        ).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            sync_deadline_notifications(user.id)
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            return redirect(url_for("dashboard.index"))
        flash("Invalid username/email or password.", "danger")
    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        role = form.role.data if form.role.data in (ROLE_MEMBER, ROLE_PM) else ROLE_MEMBER
        user = User(
            full_name=form.full_name.data.strip(),
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            role=role,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please sign in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout", methods=["POST", "GET"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        new_email = form.email.data.strip().lower()
        existing = User.query.filter(
            User.email == new_email, User.id != current_user.id
        ).first()
        if existing:
            flash("Email is already used by another account.", "danger")
        else:
            current_user.full_name = form.full_name.data.strip()
            current_user.email = new_email
            if form.new_password.data:
                current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Profile updated successfully.", "success")
            return redirect(url_for("auth.profile"))
    return render_template("profile/index.html", form=form)


@auth_bp.route("/admin/users")
@login_required
@role_required(ROLE_ADMIN)
def manage_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("auth/users.html", users=users, valid_roles=VALID_ROLES)


@auth_bp.route("/admin/users/<int:user_id>/role", methods=["POST"])
@login_required
@role_required(ROLE_ADMIN)
def update_user_role(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("auth.manage_users"))
    new_role = request.form.get("role")
    if new_role not in VALID_ROLES:
        flash("Invalid role selected.", "danger")
        return redirect(url_for("auth.manage_users"))
    if user.id == current_user.id and new_role != ROLE_ADMIN:
        flash("You cannot demote your own Admin account.", "warning")
        return redirect(url_for("auth.manage_users"))
    user.role = new_role
    db.session.commit()
    flash(f"Updated role for {user.full_name} to {new_role}.", "success")
    return redirect(url_for("auth.manage_users"))


@auth_bp.route("/admin/users/<int:user_id>/delete", methods=["POST"])
@login_required
@role_required(ROLE_ADMIN)
def delete_user(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("auth.manage_users"))
    if user.id == current_user.id:
        flash("You cannot delete your own account.", "warning")
        return redirect(url_for("auth.manage_users"))
    db.session.delete(user)
    db.session.commit()
    flash(f"User {user.username} deleted.", "success")
    return redirect(url_for("auth.manage_users"))
