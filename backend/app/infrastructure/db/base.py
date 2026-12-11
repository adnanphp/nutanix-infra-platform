"""SQLAlchemy declarative base.

Domain entities live in app/domain and are pure Python.
ORM models live in app/infrastructure/db/models.py and inherit from Base.
The two are deliberately separate — repositories map between them.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
