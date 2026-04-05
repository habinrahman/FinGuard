"""Database engine and session factory."""

from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()
_url = settings.database_url

_connect_args: dict[str, Any] = {}
if _url.startswith(("postgresql", "postgres")):
    # Seconds before TCP connect fails (avoids hanging workers on bad host/firewall).
    _connect_args["connect_timeout"] = 10

engine = create_engine(
    _url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    pool_recycle=2800,
    connect_args=_connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
