"""Argon2id password hashing. Uses argon2-cffi's PasswordHasher."""

from argon2 import PasswordHasher as _Argon2Hasher
from argon2.exceptions import VerifyMismatchError


class Argon2PasswordHasher:
    """Concrete PasswordHasher using Argon2id with secure defaults.

    Defaults from argon2-cffi are already OWASP-recommended:
    time_cost=3, memory_cost=64MB, parallelism=4, hash_len=32, salt_len=16.
    """

    def __init__(self) -> None:
        self._hasher = _Argon2Hasher()

    def hash(self, password: str) -> str:
        if not password or len(password) < 8:
            raise ValueError("Password must be at least 8 characters")
        return self._hasher.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        try:
            return self._hasher.verify(password_hash, password)
        except VerifyMismatchError:
            return False
        except Exception:
            # Malformed hash or other error — treat as verification failure
            return False
