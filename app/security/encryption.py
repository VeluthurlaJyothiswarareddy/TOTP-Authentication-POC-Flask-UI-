"""
Fernet symmetric encryption for TOTP secrets at rest.
The key MUST be supplied via FERNET_KEY environment variable in production.
"""
from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


def _get_fernet() -> Fernet:
    settings = get_settings()
    key = (settings.fernet_key or "").strip()
    if not key:
        raise RuntimeError(
            "FERNET_KEY is not set. Generate one with: "
            "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
        )
    return Fernet(key.encode("utf-8"))


def encrypt_secret(plain: str) -> str:
    """Encrypt a TOTP secret (base32 string) for database storage."""
    f = _get_fernet()
    token = f.encrypt(plain.encode("utf-8"))
    return token.decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    """Decrypt stored TOTP secret back to plaintext for pyotp."""
    f = _get_fernet()
    try:
        return f.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Could not decrypt TOTP secret (wrong key or corrupt data).") from exc
