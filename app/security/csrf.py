"""
Lightweight CSRF protection for state-changing form posts.
Token is stored in the signed Flask session and must match the hidden form field.
"""
import secrets

from flask import session


def ensure_csrf_token() -> str:
    """Ensure session has a CSRF token and return it (creates one if missing)."""
    token = session.get("csrf_token")
    if not token or not isinstance(token, str):
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def validate_csrf(form_token: str | None) -> bool:
    """Return True if the submitted token matches the session token."""
    session_token = session.get("csrf_token")
    if not session_token or not form_token:
        return False
    return secrets.compare_digest(session_token, form_token)
