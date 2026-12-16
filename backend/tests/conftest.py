"""Shared fixtures — testcontainers PostgreSQL for integration + e2e tests."""

import contextlib
import os

# Force test environment before any app module is imported.
# Without this, settings.environment defaults to "development" and
# POST /vms would try to enqueue through Celery (which needs Redis auth).
os.environ.setdefault("ENVIRONMENT", "test")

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


@pytest.fixture
def seeded_user(pg_engine, seeded_org):
    """Seed a real user row in the DB and return its id.

    Needed for operations.user_id FK — tests that create VMs via VMService
    also create an operation, and that operation's user_id must reference
    an actual user row.
    """
    from app.domain.user import Role, User
    from app.infrastructure.db.repositories_auth import SqlUserRepository

    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)
    session: Session = SessionLocal()
    try:
        repo = SqlUserRepository(session)
        # Idempotent — if a user with this email exists, reuse
        existing = repo.get_by_email("seeded@test.local")
        if existing is not None and existing.id is not None:
            return existing.id
        user = repo.add(
            User(
                email="seeded@test.local",
                password_hash="not-a-real-hash",
                organization_id=seeded_org,
                role=Role.ADMIN,
                full_name="Seeded User",
            )
        )
        assert user.id is not None
        return user.id
    finally:
        session.close()


@pytest.fixture
def celery_eager_mode(monkeypatch):
    """Run Celery tasks synchronously in-process — no broker needed.

    task_always_eager=True → .delay() and .apply_async() execute immediately.
    task_eager_propagates=False → exceptions don't bubble up, retries run
    through the full lifecycle (this is what we want for retry tests).
    """
    from app.worker.celery_app import celery_app

    monkeypatch.setattr(celery_app.conf, "task_always_eager", True)
    monkeypatch.setattr(celery_app.conf, "task_eager_propagates", False)
    yield


@pytest.fixture(autouse=True)
def _reset_circuit_breaker():
    """Reset the AHV circuit breaker between tests."""
    from app.application.circuit_breaker import CircuitState
    from app.infrastructure.integrations.ahv_client import ahv_circuit

    ahv_circuit._state = CircuitState.CLOSED
    ahv_circuit._failure_count = 0
    ahv_circuit._opened_at = None
    ahv_circuit._half_open_calls = 0
    yield
