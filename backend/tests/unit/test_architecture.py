"""Architecture tests — enforce layer boundaries.

Rules:
  1. Domain must not import FastAPI, SQLAlchemy, or httpx.
  2. Domain must not import from application, infrastructure, or api.
"""

import ast
from pathlib import Path

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "app" / "domain"

FORBIDDEN_IN_DOMAIN = {
    "fastapi",
    "sqlalchemy",
    "httpx",
    "alembic",
    "app.application",
    "app.infrastructure",
    "app.api",
}


def _imports_in(path: Path) -> list[str]:
    tree = ast.parse(path.read_text())
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    return imports


def test_domain_has_no_forbidden_imports() -> None:
    violations: list[str] = []
    for py_file in DOMAIN_DIR.rglob("*.py"):
        for imp in _imports_in(py_file):
            for forbidden in FORBIDDEN_IN_DOMAIN:
                if imp == forbidden or imp.startswith(forbidden + "."):
                    violations.append(f"{py_file.name}: {imp}")
    assert not violations, f"Domain layer violations: {violations}"
