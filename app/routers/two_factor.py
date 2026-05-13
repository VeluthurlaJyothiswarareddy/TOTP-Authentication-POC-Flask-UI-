"""
Two-factor enrollment blueprint: QR provisioning and first OTP verification.
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pydantic import ValidationError

from app.config import get_settings
from app.database import get_db
from app.decorators import login_required
from app.models.user import User
from app.schemas.forms import OtpForm
from app.security.csrf import ensure_csrf_token, validate_csrf
from app.services import two_factor_service
from app.utils import totp as totp_util
from app.utils.auth import clear_pending_totp_enrollment, get_pending_totp_enrollment, set_pending_totp_enrollment
from app.utils.qr import provisioning_uri_to_data_url

bp = Blueprint("two_factor", __name__)
settings = get_settings()


@bp.get("/enable-2fa")
@login_required
def enable_2fa(user: User):
    """
    Start enrollment: generate a new secret, store plaintext in session until OTP is confirmed,
    and show QR + instructions.
    """
    if user.is_2fa_enabled:
        flash("Two-factor authentication is already enabled.", "info")
        return redirect(url_for("auth.dashboard"))

    existing = get_pending_totp_enrollment()
    if existing:
        secret = existing
    else:
        secret = two_factor_service.prepare_enrollment_secret()
        set_pending_totp_enrollment(secret)

    issuer = settings.app_name
    uri = totp_util.build_provisioning_uri(secret, user.email, issuer)
    qr_data_url = provisioning_uri_to_data_url(uri)
    csrf = ensure_csrf_token()

    return render_template(
        "enable_2fa.html",
        user=user,
        csrf_token=csrf,
        qr_data_url=qr_data_url,
        issuer=issuer,
        app_name=settings.app_name,
        manual_secret=secret,
    )


@bp.post("/verify-2fa")
@login_required
def verify_2fa(user: User):
    """
    Confirm enrollment: verify OTP against pending secret, then persist encrypted secret.
    """
    db = get_db()
    if user.is_2fa_enabled:
        flash("2FA is already enabled.", "info")
        return redirect(url_for("auth.dashboard"))

    csrf_token = request.form.get("csrf_token")
    if not validate_csrf(csrf_token):
        flash("Invalid or missing CSRF token.", "error")
        return redirect(url_for("two_factor.enable_2fa"))

    pending = get_pending_totp_enrollment()
    if not pending:
        flash("Enrollment session expired. Open Enable 2FA again.", "error")
        return redirect(url_for("two_factor.enable_2fa"))

    try:
        data = OtpForm(otp=request.form.get("otp", "").strip(), csrf_token=csrf_token or "")
    except ValidationError as e:
        flash("; ".join(err["msg"] for err in e.errors()), "error")
        return redirect(url_for("two_factor.enable_2fa"))

    if not two_factor_service.verify_enrollment_otp(pending, data.otp):
        flash("Invalid code. Ensure your device time is correct and try again.", "error")
        return redirect(url_for("two_factor.enable_2fa"))

    try:
        two_factor_service.finalize_enrollment(db, user, pending)
    except RuntimeError as exc:
        flash(str(exc), "error")
        return redirect(url_for("auth.dashboard"))

    clear_pending_totp_enrollment()
    flash("Two-factor authentication is now enabled.", "success")
    return redirect(url_for("auth.dashboard"))
