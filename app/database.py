"""
SQLAlchemy engine and session factory.
Per-request DB session is stored on Flask ``g`` and closed on app teardown.
"""
from flask import g
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


settings = get_settings()

# check_same_thread=False allows SQLite use across multiple Flask worker threads.
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Return the SQLAlchemy session for the current request (Flask ``g``)."""
    if "db" not in g:
        g.db = SessionLocal()
    return g.db


def close_db(_e=None) -> None:
    """Close the request-scoped session if it was opened."""
    db: Session | None = g.pop("db", None)
    if db is not None:
        db.close()
