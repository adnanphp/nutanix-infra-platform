# ADR-002: Testcontainers for Integration Tests

- **Status:** Accepted
- **Date:** 2026-12-15
- **Deciders:** Adnan (project owner)
- **Context:** Phase 6.6 added integration tests that need a real PostgreSQL. Options were: (a) use the CI `services:` block only, (b) point tests at the developer's running `docker-compose.backend.yml` postgres, (c) use testcontainers to spin up a fresh PostgreSQL per test session.

## Decision

Use **testcontainers** (`testcontainers.postgres.PostgresContainer`) to spin up a fresh PostgreSQL per test session, run `alembic upgrade head` inside the fixture, and tear down at session end.

## Consequences

**Positive:**
- Tests are **self-contained** — `pytest` works from any machine with Docker, regardless of local DB state
- Every CI run and local run gets a **fresh DB** — no pollution from prior runs
- **Migrations are exercised** on every test session — a broken migration fails loudly before any deploy
- Schema assertions (`test_migrations.py`) **catch schema drift** between ORM models and actual DB
- No dependency on `services:` block being healthy in CI — tests bring their own DB
- The test suite catches bugs that a "developer's local DB" approach would miss (e.g. the "alembic_version stamped but tables missing" bug from session 6.5)

**Negative:**
- Test session startup takes **~10–15 seconds** (image pull + container start)
- Requires Docker to be running wherever tests run
- `testcontainers` pulls `postgres:16-alpine` and `testcontainers/ryuk:0.8.1` — first run downloads ~100MB
- CI job duration increases by ~30–40 seconds

## Alternatives considered

- **CI `services:` block only** — rejected: tests would only be "real DB" in CI, not locally. Local developers would hit a different code path (their dev DB) than CI, hiding bugs.
- **Point tests at dev postgres** — rejected: tests would pollute the dev DB, and any `docker compose down -v` or manual state change would break the test suite. This is the exact class of bug that hit session 6.5 (migration missing locally).
- **sqlite in-memory** — rejected: SQLite lacks features used here (foreign keys must be enabled explicitly, `ILIKE` differs, no `CREATE TYPE`, etc.). Schema drift would go undetected.

## References

- [testcontainers-python](https://github.com/testcontainers/testcontainers-python)
- [Alembic docs — run migrations programmatically](https://alembic.sqlalchemy.org/en/latest/api/commands.html)
- Session 6.5 bug: alembic_version stamped with head revision but `vms`/`operations` tables absent → 500 `UndefinedTable`
