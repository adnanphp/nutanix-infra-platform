"""Integration test fixtures — use the real PostgreSQL container."""

import contextlib
import os

import pytest
from app.infrastructure.db import models  # noqa: F401  — register models
from app.infrastructure.db.base import Base
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture(scope="session")
def pg_engine():
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://platform:platform@localhost:5432/platform",
    )
    engine = create_engine(url, echo=False)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(pg_engine):
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    session: Session = SessionLocal()
    try:
        yield session
    finally:
        # The test may have left the session in a "needs rollback" state
        # (e.g. after an IntegrityError). Roll back before truncating.
        with contextlib.suppress(Exception):
            session.rollback()
        # Fresh transaction for cleanup
        try:
            session.execute(text("TRUNCATE operations, vms RESTART IDENTITY CASCADE"))
            session.commit()
        except Exception:
            session.rollback()
        finally:
            session.close()
