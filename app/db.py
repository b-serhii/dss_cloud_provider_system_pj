from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models.base import Base

engine = create_engine(settings.sqlalchemy_url, echo=False, future=True)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
    expire_on_commit=False,
)


def ensure_database_exists() -> None:
    temp_url = settings.sqlalchemy_url.rsplit(f"/{settings.db_name}", 1)[0] + "/mysql"
    admin_engine = create_engine(temp_url, echo=False, future=True)
    try:
        with admin_engine.begin() as connection:
            connection.execute(text(f"CREATE DATABASE IF NOT EXISTS `{settings.db_name}` CHARACTER SET {settings.db_charset}"))
    finally:
        admin_engine.dispose()


def init_db(reset: bool = True) -> None:
    ensure_database_exists()
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@contextmanager
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
