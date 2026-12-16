"""Unit tests for the SSE operation stream endpoint."""

import json

import pytest
from app.api.main import app
from app.api.v1.auth_deps import get_current_user
from app.api.v1.deps import get_db_session
from app.domain.operation import Operation, OperationAction, OperationStatus
from app.domain.user import Role, User
from fastapi.testclient import TestClient


class _FakeOpRepo:
    def __init__(self, op: Operation | None = None):
        self._ops = {op.id: op} if op else {}
        self._next = 2

    def add(self, op):
        op.id = self._next
        self._next += 1
        self._ops[op.id] = op
        return op

    def get_by_id(self, op_id):
        return self._ops.get(op_id)

    def update(self, op):
        if op.id in self._ops:
            self._ops[op.id] = op
            return op
        raise ValueError(f"operation {op.id} not found")


class _FakeUserRepo:
    def __init__(self, user: User | None = None):
        self._users = {user.id: user} if user else {}

    def get_by_id(self, user_id):
        return self._users.get(user_id)


@pytest.fixture
def client_and_repos():
    """Build a client with a fake DB session overridden."""
    op = Operation(
        vm_ext_id="",
        action=OperationAction.CREATE.value,
        user_id=1,
        status=OperationStatus.SUCCEEDED,
        result={"id": 1, "name": "test-vm"},
    )
    op.id = 1
    op_repo = _FakeOpRepo(op)
    user = User(
        id=1,
        email="sse@acme.com",
        password_hash="x",
        organization_id=1,
        role=Role.ADMIN,
    )
    user_repo = _FakeUserRepo(user)

    def _get_db():
        # Return a fake session-like object with expire_all
        class FakeSession:
            def expire_all(self):
                pass

        yield FakeSession()

    def _get_user():
        return user

    # Override the dependencies the route uses
    app.dependency_overrides[get_db_session] = _get_db
    app.dependency_overrides[get_current_user] = _get_user

    # Patch the repositories the route constructs internally
    import app.api.v1.operations_events as oe

    original_op_repo = oe.SqlOperationRepository
    original_user_repo = oe.SqlUserRepository
    oe.SqlOperationRepository = lambda db: op_repo
    oe.SqlUserRepository = lambda db: user_repo

    yield TestClient(app), op_repo

    oe.SqlOperationRepository = original_op_repo
    oe.SqlUserRepository = original_user_repo
    app.dependency_overrides.clear()


def test_sse_returns_event_stream(client_and_repos):
    """The endpoint returns text/event-stream with the operation data."""
    client, _ = client_and_repos
    with client.stream("GET", "/api/v1/operations/1/events") as response:
        assert response.status_code == 200
        assert "text/event-stream" in response.headers["content-type"]
        # Read the first event line
        lines = []
        for line in response.iter_lines():
            lines.append(line)
            if line.startswith("data: "):
                break
        data_line = next(ln for ln in lines if ln.startswith("data: "))
        payload = json.loads(data_line[6:])
        assert payload["operation_id"] == 1
        assert payload["status"] == "succeeded"


def test_sse_404_for_missing_operation(client_and_repos):
    """Unknown operation → 404 before stream opens."""
    client, _ = client_and_repos
    r = client.get("/api/v1/operations/999/events")
    assert r.status_code == 404


def test_sse_requires_auth(client_and_repos):
    """No auth → 401."""
    client, _ = client_and_repos
    app.dependency_overrides.pop(get_current_user, None)
    r = client.get("/api/v1/operations/1/events")
    assert r.status_code == 401
