"""
Bcrypt password hashing via passlib (production-style, slow by design).
"""
from passlib.context import CryptContext

# bcrypt is the default industry choice for password storage.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password for persistence."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True if the password matches the stored hash."""
    return pwd_context.verify(plain_password, hashed_password)
