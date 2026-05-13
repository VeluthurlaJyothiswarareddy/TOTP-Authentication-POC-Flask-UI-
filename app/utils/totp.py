"""
TOTP helpers built on pyotp (Google Authenticator compatible).
"""
import pyotp


def random_base32_secret() -> str:
    """Generate a new random base32 secret for provisioning."""
    return pyotp.random_base32()


def build_provisioning_uri(secret: str, email: str, issuer: str) -> str:
    """
    Build otpauth:// URI for authenticator apps.
    Format: otpauth://totp/ISSUER:email?secret=SECRET&issuer=ISSUER
    """
    return pyotp.totp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def verify_totp(secret: str, token: str, valid_window: int = 1) -> bool:
    """
    Verify a 6-digit TOTP code with a small time skew window (±30s steps typical).
    """
    if not token or not token.strip():
        return False
    token = token.strip().replace(" ", "")
    if not token.isdigit() or len(token) != 6:
        return False
    totp = pyotp.TOTP(secret)
    return bool(totp.verify(token, valid_window=valid_window))
