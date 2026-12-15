"""Integration tests for OrganizationRepository and UserRepository."""

import pytest
from app.domain.user import Organization, Role, User
from app.infrastructure.db.repositories_auth import (
    SqlOrganizationRepository,
    SqlUserRepository,
)

pytestmark = pytest.mark.integration


@pytest.fixture
def org_repo(db_session):
    return SqlOrganizationRepository(db_session)


@pytest.fixture
def user_repo(db_session):
    return SqlUserRepository(db_session)


def test_add_organization(org_repo):
    saved = org_repo.add(Organization(name="Acme Corp"))
    assert saved.id is not None
    assert saved.name == "Acme Corp"

    fetched = org_repo.get_by_id(saved.id)
    assert fetched is not None
    assert fetched.name == "Acme Corp"


def test_add_user_belongs_to_org(org_repo, user_repo):
    org = org_repo.add(Organization(name="Acme"))
    saved = user_repo.add(
        User(
            email="alice@acme.com",
            password_hash="$argon2id$fake",
            organization_id=org.id,
            role=Role.ADMIN,
            full_name="Alice",
        )
    )
    assert saved.id is not None
    assert saved.role == Role.ADMIN
    assert saved.organization_id == org.id

    fetched = user_repo.get_by_email("alice@acme.com")
    assert fetched is not None
    assert fetched.full_name == "Alice"


def test_user_email_must_be_unique(user_repo, org_repo):
    org = org_repo.add(Organization(name="Acme"))
    user_repo.add(
        User(
            email="alice@acme.com",
            password_hash="x",
            organization_id=org.id,
        )
    )
    # Second user with same email should fail on unique constraint
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        user_repo.add(
            User(
                email="alice@acme.com",
                password_hash="y",
                organization_id=org.id,
            )
        )


def test_list_users_by_org(org_repo, user_repo):
    org1 = org_repo.add(Organization(name="Acme"))
    org2 = org_repo.add(Organization(name="Globex"))

    user_repo.add(User(email="a@acme.com", password_hash="x", organization_id=org1.id))
    user_repo.add(User(email="b@acme.com", password_hash="x", organization_id=org1.id))
    user_repo.add(User(email="c@globex.com", password_hash="x", organization_id=org2.id))

    acme_users = user_repo.list_by_org(org1.id)
    assert len(acme_users) == 2
    assert user_repo.count_by_org(org1.id) == 2
    assert user_repo.count_by_org(org2.id) == 1


def test_user_domain_validation():
    with pytest.raises(ValueError, match="email"):
        User(email="not-an-email", password_hash="x", organization_id=1)

    with pytest.raises(ValueError, match="organization"):
        User(email="a@b.com", password_hash="x", organization_id=0)
