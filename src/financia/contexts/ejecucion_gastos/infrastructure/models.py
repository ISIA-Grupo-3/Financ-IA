"""Modelos SQLAlchemy 2 de EjecucionGastos (`ejecucion`)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CHAR,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class GastoModel(Base):
    __tablename__ = "gastos"
    __table_args__ = (
        CheckConstraint("valor >= 0", name="valor_no_negativo"),
        CheckConstraint("proveedor_nit ~ '^[0-9]{10}$'", name="nit_diez_digitos"),
        CheckConstraint(
            "estado IN ('Propuesto', 'Confirmado', 'Anulado')",
            name="estado_valido",
        ),
        CheckConstraint(
            "("
            "estado = 'Propuesto' AND motivo_anulacion IS NULL "
            "AND confirmado_at IS NULL AND confirmado_por IS NULL "
            "AND anulado_at IS NULL AND anulado_por IS NULL"
            ") OR ("
            "estado = 'Confirmado' AND rubro_id IS NOT NULL "
            "AND confirmado_at IS NOT NULL AND confirmado_por IS NOT NULL "
            "AND motivo_anulacion IS NULL "
            "AND anulado_at IS NULL AND anulado_por IS NULL"
            ") OR ("
            "estado = 'Anulado' AND rubro_id IS NOT NULL "
            "AND confirmado_at IS NOT NULL AND confirmado_por IS NOT NULL "
            "AND motivo_anulacion IS NOT NULL "
            "AND length(btrim(motivo_anulacion)) > 0 "
            "AND anulado_at IS NOT NULL AND anulado_por IS NOT NULL"
            ")",
            name="coherencia_estado",
        ),
        Index("ix_gastos_org_estado", "organizacion_id", "estado"),
        Index("ix_gastos_convenio_rubro", "convenio_id", "rubro_id"),
        Index("ix_gastos_fecha_soporte", "fecha_soporte"),
        Index("ix_gastos_propuesta", "propuesta_id"),
        {"schema": "ejecucion"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    convenio_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rubro_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    propuesta_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    valor: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    fecha_soporte: Mapped[date] = mapped_column(Date, nullable=False)
    proveedor_nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    proveedor_nit: Mapped[str] = mapped_column(CHAR(10), nullable=False)
    es_administrativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    estado: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'Propuesto'")
    )
    motivo_anulacion: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmado_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmado_por: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    anulado_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    anulado_por: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)


class SoporteModel(Base):
    __tablename__ = "soportes"
    __table_args__ = (
        UniqueConstraint("gasto_id", name="ux_soportes_gasto"),
        CheckConstraint(
            "content_type IN ('application/pdf', 'image/jpeg', 'image/png')",
            name="content_type_valido",
        ),
        CheckConstraint(
            "tamano_bytes > 0 AND tamano_bytes <= 10485760",
            name="tamano_valido",
        ),
        CheckConstraint(
            "hash_sha256 ~ '^[0-9a-f]{64}$'", name="hash_valido"
        ),
        Index("ix_soportes_hash", "hash_sha256"),
        {"schema": "ejecucion"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    gasto_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("ejecucion.gastos.id", ondelete="RESTRICT"),
        nullable=False,
    )
    nombre_archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    tamano_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    hash_sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    contenido: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
