"""SQLAlchemy implementations of OrganizationRepository and UserRepository."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.user import Organization, Role, User
from app.infrastructure.db.models import OrganizationModel, UserModel


def _org_to_domain(row: OrganizationModel) -> Organization:
    return Organization(id=row.id, name=row.name, created_at=row.created_at)


def _user_to_domain(row: UserModel) -> User:
    return User(
        id=row.id,
        email=row.email,
        password_hash=row.password_hash,
        organization_id=row.organization_id,
        role=Role(row.role),
        full_name=row.full_name,
        is_active=row.is_active,
        created_at=row.created_at,
    )


class SqlOrganizationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, org: Organization) -> Organization:
        row = OrganizationModel(name=org.name)
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _org_to_domain(row)

    def get_by_id(self, org_id: int) -> Organization | None:
        row = self._session.get(OrganizationModel, org_id)
        return _org_to_domain(row) if row else None

    def get_by_name(self, name: str) -> Organization | None:
        row = self._session.execute(
            select(OrganizationModel).where(OrganizationModel.name == name)
        ).scalar_one_or_none()
        return _org_to_domain(row) if row else None

    def list_all(self) -> list[Organization]:
        rows = (
            self._session.execute(select(OrganizationModel).order_by(OrganizationModel.id))
            .scalars()
            .all()
        )
        return [_org_to_domain(r) for r in rows]


class SqlUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> User:
        row = UserModel(
            email=user.email,
            password_hash=user.password_hash,
            organization_id=user.organization_id,
            role=user.role.value,
            full_name=user.full_name,
            is_active=user.is_active,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _user_to_domain(row)

    def get_by_id(self, user_id: int) -> User | None:
        row = self._session.get(UserModel, user_id)
        return _user_to_domain(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        row = self._session.execute(
            select(UserModel).where(UserModel.email == email)
        ).scalar_one_or_none()
        return _user_to_domain(row) if row else None

    def list_by_org(self, org_id: int) -> list[User]:
        rows = (
            self._session.execute(
                select(UserModel).where(UserModel.organization_id == org_id).order_by(UserModel.id)
            )
            .scalars()
            .all()
        )
        return [_user_to_domain(r) for r in rows]

    def count_by_org(self, org_id: int) -> int:
        return self._session.execute(
            select(func.count()).select_from(UserModel).where(UserModel.organization_id == org_id)
        ).scalar_one()
