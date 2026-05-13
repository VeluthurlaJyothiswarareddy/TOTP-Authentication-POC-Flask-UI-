"""
Session-backed authentication helpers for HTML routes (Flask signed cookie session).
"""
from flask import session
from sqlalchemy.orm import Session

from app.models.user import User


def get_user_by_session(db: Session) -> User | None:
    """Load the logged-in user from session, if any."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    user = db.get(User, int(user_id))
    if user is None:
        session.clear()
    return user


def login_user(user: User) -> None:
    """Establish an authenticated session (after password and optional OTP checks)."""
    session.permanent = True
    session["user_id"] = user.id
    session["username"] = user.username


def logout_user() -> None:
    """Clear session data on logout."""
    session.clear()


def set_pending_2fa_login(user_id: int) -> None:
    """After password OK with 2FA on: remember user until OTP is verified."""
    session.pop("user_id", None)
    session["pending_2fa_user_id"] = user_id


def get_pending_2fa_user_id() -> int | None:
    uid = session.get("pending_2fa_user_id")
    return int(uid) if uid is not None else None


def clear_pending_2fa() -> None:
    session.pop("pending_2fa_user_id", None)


def set_pending_totp_enrollment(secret: str) -> None:
    """Temporary plaintext secret while user completes first OTP verification."""
    session["pending_totp_secret"] = secret


def get_pending_totp_enrollment() -> str | None:
    s = session.get("pending_totp_secret")
    return str(s) if s else None


def clear_pending_totp_enrollment() -> None:
    session.pop("pending_totp_secret", None)
