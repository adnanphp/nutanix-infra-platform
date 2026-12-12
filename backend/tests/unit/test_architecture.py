"""Architecture tests — enforce layer boundaries.

Rules:
  1. Domain must not import FastAPI, SQLAlchemy, httpx, or any app layer
     other than domain.
  2. Application may import domain and application only — not infrastructure,
     not api, not FastAPI/SQLAlchemy/httpx.
"""

import ast
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[2] / "app"

FORBIDDEN_IN_DOMAIN = {
    "fastapi",
    "sqlalchemy",
    "httpx",
    "alembic",
    "app.application",
    "app.infrastructure",
    "app.api",
}

FORBIDDEN_IN_APPLICATION = {
    "fastapi",
    "sqlalchemy",
    "httpx",
    "alembic",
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


def _violations_in(directory: Path, forbidden: set[str]) -> list[str]:
    violations: list[str] = []
    for py_file in directory.rglob("*.py"):
        for imp in _imports_in(py_file):
            for forbidden_module in forbidden:
                if imp == forbidden_module or imp.startswith(forbidden_module + "."):
                    violations.append(f"{py_file.relative_to(APP_ROOT)}: {imp}")
    return violations


def test_domain_has_no_forbidden_imports() -> None:
    violations = _violations_in(APP_ROOT / "domain", FORBIDDEN_IN_DOMAIN)
    assert not violations, f"Domain layer violations: {violations}"


def test_application_has_no_forbidden_imports() -> None:
    violations = _violations_in(APP_ROOT / "application", FORBIDDEN_IN_APPLICATION)
    assert not violations, f"Application layer violations: {violations}"
