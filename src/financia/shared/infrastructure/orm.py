"""Base declarativa de SQLAlchemy 2 y convenciones de nombres.

Todos los modelos de infraestructura de los seis contextos heredan de esta
base. Es la única dependencia compartida de persistencia; no contiene reglas de
negocio.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

CONVENCION_NOMBRES = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarativa con metadatos y convención de restricciones."""

    metadata = MetaData(naming_convention=CONVENCION_NOMBRES)
