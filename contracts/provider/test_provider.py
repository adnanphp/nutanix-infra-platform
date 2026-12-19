"""Pact provider verification — backend must satisfy frontend's contract."""
import os
from pathlib import Path

from pact import Verifier


def test_provider_honours_contract():
    pact_file = Path(__file__).parent.parent.parent / "pacts" / "frontend-backend.json"
    if not pact_file.exists():
        raise SystemExit(f"Pact file not found: {pact_file}. Run consumer tests first.")

    verifier = Verifier(
        provider="backend",
        provider_base_url=os.environ.get("PROVIDER_URL", "http://localhost:8001"),
    )
    verifier.verify_pacts(
        str(pact_file),
        provider_states_setup_url="http://localhost:8001/_pact/provider_states",
    )
