"""Modelos SQLAlchemy 2 de AsistenciaIA (`asistencia`)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class PropuestaExtraccionModel(Base):
    __tablename__ = "propuestas_extraccion"
    __table_args__ = (
        CheckConstraint("length(btrim(modelo)) > 0", name="modelo_no_vacio"),
        CheckConstraint(
            "length(btrim(version_prompt)) > 0", name="version_prompt_no_vacia"
        ),
        CheckConstraint(
            "saldo_resultante IS NULL OR saldo_resultante >= 0",
            name="saldo_no_negativo",
        ),
        Index("ix_propuestas_gasto", "gasto_id"),
        Index("ix_propuestas_org_fecha", "organizacion_id", text("emitida_at DESC")),
        {"schema": "asistencia"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    gasto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    modelo: Mapped[str] = mapped_column(String(100), nullable=False)
    version_prompt: Mapped[str] = mapped_column(String(50), nullable=False)
    convenio_propuesto_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    rubro_propuesto_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    saldo_resultante: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2), nullable=True
    )
    emitida_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class PropuestaCampoModel(Base):
    __tablename__ = "propuesta_campos"
    __table_args__ = (
        UniqueConstraint("propuesta_id", "campo", name="ux_propuesta_campo"),
        CheckConstraint(
            "campo IN ('proveedor', 'nit', 'fecha', 'valor', 'items')",
            name="campo_valido",
        ),
        CheckConstraint(
            "confianza >= 0 AND confianza <= 1", name="confianza_valida"
        ),
        Index("ix_propuesta_campos_propuesta", "propuesta_id"),
        {"schema": "asistencia"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    propuesta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("asistencia.propuestas_extraccion.id", ondelete="RESTRICT"),
        nullable=False,
    )
    campo: Mapped[str] = mapped_column(String(20), nullable=False)
    valor: Mapped[dict | list | str | int | float | None] = mapped_column(
        JSONB, nullable=False
    )
    confianza: Mapped[Decimal] = mapped_column(Numeric(4, 3), nullable=False)
