"""Shared fixtures — testcontainers PostgreSQL for integration + e2e tests."""

import contextlib
import os

import pytest
from app.domain.user import Organization
from app.infrastructure.db import models  # noqa: F401 — register models
from app.infrastructure.db.base import Base
from app.infrastructure.db.repositories_auth import SqlOrganizationRepository
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from testcontainers.postgres import PostgresContainer


@pytest.fixture(scope="session")
def pg_engine():
    """Spin up a fresh PostgreSQL container, run alembic, yield engine, tear down."""
    with PostgresContainer("postgres:16-alpine") as pg:
        url = pg.get_connection_url().replace("postgresql+psycopg2://", "postgresql+psycopg://")
        os.environ["DATABASE_URL"] = url

        from app.core.config import settings

        settings.database_url = url

        from alembic import command
        from alembic.config import Config

        alembic_cfg = Config("alembic.ini")
        alembic_cfg.set_main_option("sqlalchemy.url", url)
        command.upgrade(alembic_cfg, "head")

        engine = create_engine(url, echo=False)
        yield engine
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def db_session(pg_engine):
    """Per-test session with table truncation between tests."""
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    session: Session = SessionLocal()
    try:
        yield session
    finally:
        with contextlib.suppress(Exception):
            session.rollback()
        session.execute(
            text("TRUNCATE users, organizations, operations, vms RESTART IDENTITY CASCADE")
        )
        session.commit()
        session.close()


@pytest.fixture
def seeded_org(pg_engine):
    """Ensure an organization named 'test-org-1' exists; return its id.

    Idempotent: if a prior test already created it (e.g., when the test
    doesn't use db_session so no truncate happened), reuse the existing row.
    This handles the e2e tests which don't truncate between tests.
    """
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    session: Session = SessionLocal()
    try:
        repo = SqlOrganizationRepository(session)
        existing = repo.get_by_name("test-org-1")
        if existing is not None and existing.id is not None:
            return existing.id
        org = repo.add(Organization(name="test-org-1"))
        assert org.id is not None
        return org.id
    finally:
        session.close()
