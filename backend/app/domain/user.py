"""User, Organization, and Role domain entities. Pure Python — no I/O."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class Role(StrEnum):
    """Authorization roles within an organization."""

    ADMIN = "admin"  # manage users, all VMs in org
    OPERATOR = "operator"  # create/power/delete VMs in org
    VIEWER = "viewer"  # read-only


@dataclass
class Organization:
    """Tenant container. All resources belong to exactly one org."""

    name: str
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.name or len(self.name) > 100:
            raise ValueError("Organization name must be 1-100 characters")


@dataclass
class User:
    """A user account. Belongs to exactly one organization."""

    email: str
    password_hash: str
    organization_id: int
    role: Role = Role.VIEWER
    full_name: str = ""
    is_active: bool = True
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not self.email or "@" not in self.email:
            raise ValueError("User email must be valid")
        if len(self.email) > 255:
            raise ValueError("User email must be at most 255 characters")
        if self.organization_id < 1:
            raise ValueError("User must belong to an organization")

    def has_role(self, *roles: Role) -> bool:
        """Check if this user has any of the given roles."""
        return self.role in roles
