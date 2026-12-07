"""Modelos SQLAlchemy 2 de RendicionCuentas (`rendicion`)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class InformeEjecucionModel(Base):
    __tablename__ = "informes_ejecucion"
    __table_args__ = (
        UniqueConstraint(
            "organizacion_id",
            "convenio_id",
            "fecha_corte",
            name="ux_informe_convenio_fecha",
        ),
        CheckConstraint("total >= 0", name="total_no_negativo"),
        CheckConstraint("estado = 'Emitido'", name="estado_emitido"),
        CheckConstraint("hash_pdf ~ '^[0-9a-f]{64}$'", name="hash_valido"),
        Index("ix_informes_org_convenio", "organizacion_id", "convenio_id"),
        Index("ix_informes_fecha_corte", "fecha_corte"),
        {"schema": "rendicion"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    convenio_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    fecha_corte: Mapped[date] = mapped_column(Date, nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    estado: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'Emitido'")
    )
    hash_pdf: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    pdf: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    emitido_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)


class LineaInformeModel(Base):
    __tablename__ = "lineas_informe"
    __table_args__ = (
        UniqueConstraint("informe_id", "gasto_id", name="ux_lineas_informe_gasto"),
        CheckConstraint("valor >= 0", name="valor_no_negativo"),
        CheckConstraint(
            "proveedor_nit ~ '^[0-9]{10}$'", name="nit_diez_digitos"
        ),
        CheckConstraint(
            "soporte_hash_sha256 ~ '^[0-9a-f]{64}$'", name="hash_valido"
        ),
        Index("ix_lineas_informe", "informe_id"),
        Index("ix_lineas_rubro", "rubro_id"),
        {"schema": "rendicion"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    informe_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("rendicion.informes_ejecucion.id", ondelete="RESTRICT"),
        nullable=False,
    )
    gasto_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    rubro_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    fecha_soporte: Mapped[date] = mapped_column(Date, nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    proveedor_nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    proveedor_nit: Mapped[str] = mapped_column(CHAR(10), nullable=False)
    soporte_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    soporte_nombre_archivo: Mapped[str] = mapped_column(String(255), nullable=False)
    soporte_hash_sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
