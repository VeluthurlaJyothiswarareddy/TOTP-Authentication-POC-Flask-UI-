"""
Authentication blueprint: register, login, logout, dashboard, login OTP step.
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.database import get_db
from app.decorators import login_required
from app.models.user import User
from app.schemas.forms import LoginForm, OtpForm, RegisterForm
from app.security.csrf import ensure_csrf_token, validate_csrf
from app.services import two_factor_service
from app.services import user_service
from app.utils.auth import (
    clear_pending_2fa,
    get_pending_2fa_user_id,
    get_user_by_session,
    login_user,
    logout_user,
    set_pending_2fa_login,
)

bp = Blueprint("auth", __name__)
settings = get_settings()


@bp.get("/register")
def register_page():
    """Registration form (HTML)."""
    db = get_db()
    if get_user_by_session(db):
        return redirect(url_for("auth.dashboard"))
    csrf = ensure_csrf_token()
    return render_template(
        "register.html",
        csrf_token=csrf,
        app_name=settings.app_name,
    )


@bp.post("/register")
def register_submit():
    """Create a new account after validating input and CSRF token."""
    db = get_db()
    if get_user_by_session(db):
        return redirect(url_for("auth.dashboard"))

    csrf_token = request.form.get("csrf_token")
    if not validate_csrf(csrf_token):
        flash("Invalid or missing CSRF token. Please try again.", "error")
        return redirect(url_for("auth.register"))

    try:
        data = RegisterForm(
            username=request.form.get("username", "").strip(),
            email=request.form.get("email", "").strip(),
            password=request.form.get("password", ""),
            csrf_token=csrf_token or "",
        )
    except ValidationError as e:
        flash("; ".join(err["msg"] for err in e.errors()), "error")
        return redirect(url_for("auth.register"))

    if user_service.get_user_by_username(db, data.username):
        flash("Username already taken.", "error")
        return redirect(url_for("auth.register"))
    if user_service.get_user_by_email(db, str(data.email)):
        flash("Email already registered.", "error")
        return redirect(url_for("auth.register"))

    try:
        user_service.create_user(db, data.username, str(data.email), data.password)
    except IntegrityError:
        db.rollback()
        flash("Could not create account (duplicate data).", "error")
        return redirect(url_for("auth.register"))

    flash("Account created. Please sign in.", "success")
    return redirect(url_for("auth.login"))


@bp.get("/login")
def login():
    """Login form (HTML)."""
    db = get_db()
    if get_pending_2fa_user_id() is not None:
        return redirect(url_for("auth.verify_login_otp"))
    if get_user_by_session(db):
        return redirect(url_for("auth.dashboard"))
    csrf = ensure_csrf_token()
    return render_template(
        "login.html",
        csrf_token=csrf,
        app_name=settings.app_name,
    )


@bp.post("/login")
def login_submit():
    """
    Validate credentials.
    If 2FA is off: full session. If on: redirect to OTP page with pending session flag.
    """
    db = get_db()
    if get_user_by_session(db):
        return redirect(url_for("auth.dashboard"))

    csrf_token = request.form.get("csrf_token")
    if not validate_csrf(csrf_token):
        flash("Invalid or missing CSRF token.", "error")
        return redirect(url_for("auth.login"))

    try:
        data = LoginForm(
            username=request.form.get("username", "").strip(),
            password=request.form.get("password", ""),
            csrf_token=csrf_token or "",
        )
    except ValidationError as e:
        flash("; ".join(err["msg"] for err in e.errors()), "error")
        return redirect(url_for("auth.login"))

    user = user_service.authenticate_user(db, data.username, data.password)
    if user is None:
        flash("Invalid username or password.", "error")
        return redirect(url_for("auth.login"))

    if user.is_2fa_enabled:
        set_pending_2fa_login(user.id)
        flash("Enter the 6-digit code from your authenticator app.", "info")
        return redirect(url_for("auth.verify_login_otp"))

    login_user(user)
    flash("Welcome back!", "success")
    return redirect(url_for("auth.dashboard"))


@bp.get("/verify-login-otp")
def verify_login_otp():
    """Second step of login when 2FA is enabled."""
    db = get_db()
    pending_id = get_pending_2fa_user_id()
    if pending_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("auth.login"))

    user = db.get(User, pending_id)
    if user is None or not user.is_2fa_enabled:
        clear_pending_2fa()
        flash("Session expired. Please sign in again.", "error")
        return redirect(url_for("auth.login"))

    csrf = ensure_csrf_token()
    return render_template(
        "verify_login_otp.html",
        csrf_token=csrf,
        username=user.username,
        app_name=settings.app_name,
    )


@bp.post("/verify-login-otp")
def verify_login_otp_submit():
    """Complete login by verifying TOTP for the pending user."""
    db = get_db()
    pending_id = get_pending_2fa_user_id()
    if pending_id is None:
        flash("Please sign in first.", "error")
        return redirect(url_for("auth.login"))

    csrf_token = request.form.get("csrf_token")
    if not validate_csrf(csrf_token):
        flash("Invalid or missing CSRF token.", "error")
        return redirect(url_for("auth.verify_login_otp"))

    try:
        data = OtpForm(otp=request.form.get("otp", "").strip(), csrf_token=csrf_token or "")
    except ValidationError as e:
        flash("; ".join(err["msg"] for err in e.errors()), "error")
        return redirect(url_for("auth.verify_login_otp"))

    user = db.get(User, pending_id)
    if user is None:
        clear_pending_2fa()
        flash("Session expired. Please sign in again.", "error")
        return redirect(url_for("auth.login"))

    if not two_factor_service.verify_login_otp(db, user, data.otp):
        flash("Invalid code. Try again.", "error")
        return redirect(url_for("auth.verify_login_otp"))

    clear_pending_2fa()
    login_user(user)
    flash("Signed in with two-factor authentication.", "success")
    return redirect(url_for("auth.dashboard"))


@bp.get("/dashboard")
@login_required
def dashboard(user: User):
    """Protected home: 2FA status and navigation."""
    csrf = ensure_csrf_token()
    return render_template(
        "dashboard.html",
        user=user,
        csrf_token=csrf,
        app_name=settings.app_name,
    )


@bp.get("/logout")
def logout():
    """End session and return to login."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
