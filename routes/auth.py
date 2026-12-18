"""Authentication: register, login, logout with safe post-login redirects."""
from urllib.parse import urlparse

from flask import (
    Blueprint, flash, redirect, render_template, request, url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from models.user import User

bp = Blueprint("auth", __name__)


def safe_next(target):
    """Only allow local, single-slash paths after login."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        return None
    if not target.startswith("/") or target.startswith("//"):
        return None
    return target


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"

        user = User.authenticate(identity, password)
        if user is None:
            flash("Those credentials do not match an account.", "error")
        else:
            login_user(user, remember=remember)
            flash(f"Welcome back, {user.full_name.split()[0]}.", "success")
            target = safe_next(request.args.get("next")) or url_for(
                "dashboard.index"
            )
            return redirect(target)

    return render_template("auth/login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        errors = []
        if len(full_name) < 2:
            errors.append("Please enter your full name.")
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Please enter a valid email address.")
        if len(username) < 3 or not username.replace("_", "").isalnum():
            errors.append("Username needs at least 3 letters or numbers.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")

        if not errors:
            db_user = User.find_by_identity(username) or User.find_by_identity(
                email
            )
            if db_user:
                errors.append("That username or email is already registered.")

        if errors:
            for message in errors:
                flash(message, "error")
        else:
            user = User.create(full_name, email, username, password)
            login_user(user)
            flash("Your workspace is ready. Welcome aboard!", "success")
            target = safe_next(request.args.get("next")) or url_for(
                "dashboard.index"
            )
            return redirect(target)

    return render_template("auth/register.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))
