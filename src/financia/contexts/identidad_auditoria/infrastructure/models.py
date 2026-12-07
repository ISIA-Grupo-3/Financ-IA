"""Modelos SQLAlchemy 2 de IdentidadAuditoria (`identidad`)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class OrganizacionModel(Base):
    __tablename__ = "organizaciones"
    __table_args__ = (
        CheckConstraint("length(btrim(nombre)) > 0", name="nombre_no_vacio"),
        {"schema": "identidad"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class UsuarioModel(Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        UniqueConstraint("organizacion_id", "email", name="ux_usuarios_org_email"),
        CheckConstraint("length(btrim(nombre)) > 0", name="nombre_no_vacio"),
        CheckConstraint(
            "rol IN ('tesorero', 'director', 'admin')", name="rol_valido"
        ),
        Index("ix_usuarios_organizacion", "organizacion_id"),
        {"schema": "identidad"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("identidad.organizaciones.id", ondelete="RESTRICT"),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False)
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class RegistroAuditoriaModel(Base):
    __tablename__ = "registros_auditoria"
    __table_args__ = (
        CheckConstraint(
            "actor_tipo IN ('Humano', 'Agente', 'Sistema')",
            name="actor_tipo_valido",
        ),
        CheckConstraint("length(btrim(accion)) > 0", name="accion_no_vacia"),
        Index(
            "ix_auditoria_org_fecha",
            "organizacion_id",
            text("ocurrido_at DESC"),
        ),
        Index("ix_auditoria_entidad", "entidad", "entidad_id"),
        Index("ix_auditoria_accion", "accion"),
        Index("gin_auditoria_cambios", "cambios", postgresql_using="gin"),
        {"schema": "identidad"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    usuario_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    actor_tipo: Mapped[str] = mapped_column(String(10), nullable=False)
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    entidad: Mapped[str] = mapped_column(String(50), nullable=False)
    entidad_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    cambios: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    ocurrido_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
