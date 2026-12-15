"""Verify alembic upgrade head produces the expected schema.

This test specifically catches the "alembic_version stamped but tables
missing" bug that occurred in session 6.5.
"""

import pytest
from app.infrastructure.db.base import Base
from sqlalchemy import inspect

pytestmark = pytest.mark.integration


def test_all_expected_tables_exist(pg_engine):
    inspector = inspect(pg_engine)
    tables = set(inspector.get_table_names())
    assert "vms" in tables, f"missing vms table; got {tables}"
    assert "operations" in tables, f"missing operations table; got {tables}"
    assert "alembic_version" in tables


def test_vms_table_schema(pg_engine):
    inspector = inspect(pg_engine)
    cols = {c["name"]: c for c in inspector.get_columns("vms")}

    assert "id" in cols
    assert "ext_id" in cols
    assert "name" in cols
    assert "cluster_ext_id" in cols
    assert "memory_size_mib" in cols
    assert "num_sockets" in cols
    assert "num_cores_per_socket" in cols
    assert "power_state" in cols
    assert "organization_id" in cols
    assert "created_at" in cols

    # ext_id must be unique (it's the upstream identifier)
    indexes = {idx["name"]: idx for idx in inspector.get_indexes("vms")}
    assert any(
        idx.get("unique") and "ext_id" in idx.get("column_names", []) for idx in indexes.values()
    ), "ext_id should have a unique index"


def test_operations_table_has_fk_to_vms(pg_engine):
    inspector = inspect(pg_engine)
    fks = inspector.get_foreign_keys("operations")
    assert any(
        fk["referred_table"] == "vms" and "vm_ext_id" in fk["constrained_columns"] for fk in fks
    ), f"operations should FK to vms; got {fks}"


def test_metadata_matches_migrations(pg_engine):
    """Ensure ORM models and migrated schema are consistent."""
    inspector = inspect(pg_engine)
    db_tables = set(inspector.get_table_names()) - {"alembic_version"}
    model_tables = set(Base.metadata.tables.keys())
    missing = model_tables - db_tables
    assert not missing, f"ORM models have no matching DB tables: {missing}"
