"""Unit tests for DR script logic — no external services required."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from report import compute_rpo


def test_rpo_positive():
    import os
    os.environ["BACKUP_TIME"] = "2026-01-01T00:00:00+00:00"
    os.environ["RESTORE_SECONDS"] = "5"
    rpo = compute_rpo()
    assert rpo is not None
    assert rpo > 0


def test_rpo_none_when_no_backup():
    import os
    os.environ.pop("BACKUP_TIME", None)
    rpo = compute_rpo()
    assert rpo is None
