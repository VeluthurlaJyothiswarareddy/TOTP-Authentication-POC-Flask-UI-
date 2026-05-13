"""
Two-factor enrollment: generate secret, verify first OTP, persist encrypted secret.
"""
from sqlalchemy.orm import Session

from app.models.user import User
from app.security.encryption import decrypt_secret, encrypt_secret
from app.utils import totp as totp_util


def prepare_enrollment_secret() -> str:
    """New random base32 secret for TOTP provisioning."""
    return totp_util.random_base32_secret()


def verify_enrollment_otp(plain_secret: str, otp: str) -> bool:
    """Check the user's first OTP against the pending plaintext secret."""
    return totp_util.verify_totp(plain_secret, otp)


def finalize_enrollment(db: Session, user: User, plain_secret: str) -> None:
    """Encrypt secret, save, and enable 2FA flag."""
    user.totp_secret = encrypt_secret(plain_secret)
    user.is_2fa_enabled = True
    db.add(user)
    db.commit()
    db.refresh(user)


def verify_login_otp(_db: Session, user: User, otp: str) -> bool:
    """Validate OTP during login using stored encrypted secret."""
    if not user.is_2fa_enabled or not user.totp_secret:
        return False
    try:
        secret = decrypt_secret(user.totp_secret)
    except ValueError:
        return False
    return totp_util.verify_totp(secret, otp)
