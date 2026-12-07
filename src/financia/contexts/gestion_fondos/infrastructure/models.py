"""Modelos SQLAlchemy 2 de GestionFondos (`fondos`)."""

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
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class DonanteModel(Base):
    __tablename__ = "donantes"
    __table_args__ = (
        UniqueConstraint("organizacion_id", "nit", name="ux_donantes_org_nit"),
        CheckConstraint("nit ~ '^[0-9]{10}$'", name="nit_diez_digitos"),
        CheckConstraint(
            "length(btrim(razon_social)) > 0", name="razon_social_no_vacia"
        ),
        CheckConstraint(
            "length(btrim(tipo_donante)) > 0", name="tipo_donante_no_vacio"
        ),
        Index("ix_donantes_organizacion", "organizacion_id"),
        {"schema": "fondos"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    nit: Mapped[str] = mapped_column(CHAR(10), nullable=False)
    razon_social: Mapped[str] = mapped_column(String(200), nullable=False)
    tipo_donante: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)


class ConvenioModel(Base):
    __tablename__ = "convenios"
    __table_args__ = (
        CheckConstraint("length(btrim(nombre)) > 0", name="nombre_no_vacio"),
        CheckConstraint("monto >= 0", name="monto_no_negativo"),
        CheckConstraint(
            "vigencia_inicio <= vigencia_fin", name="vigencia_coherente"
        ),
        CheckConstraint(
            "0 <= porcentaje_administrativo AND porcentaje_administrativo <= 1",
            name="porcentaje_valido",
        ),
        CheckConstraint(
            "ejecutado_administrativo >= 0",
            name="ejecutado_administrativo_no_negativo",
        ),
        CheckConstraint(
            "ejecutado_administrativo <= "
            "round(monto * porcentaje_administrativo, 2)",
            name="limite_administrativo",
        ),
        CheckConstraint("version >= 0", name="version_no_negativa"),
        Index("ix_convenios_org", "organizacion_id"),
        Index("ix_convenios_donante", "organizacion_id", "donante_id"),
        Index("ix_convenios_vigencia", "vigencia_inicio", "vigencia_fin"),
        {"schema": "fondos"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    donante_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("fondos.donantes.id", ondelete="RESTRICT"),
        nullable=False,
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    vigencia_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    vigencia_fin: Mapped[date] = mapped_column(Date, nullable=False)
    porcentaje_administrativo: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), nullable=False, server_default=text("0.1000")
    )
    ejecutado_administrativo: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, server_default=text("0")
    )
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    created_by: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)


class RubroModel(Base):
    __tablename__ = "rubros"
    __table_args__ = (
        UniqueConstraint("convenio_id", "codigo", name="ux_rubros_codigo"),
        CheckConstraint("length(btrim(codigo)) > 0", name="codigo_no_vacio"),
        CheckConstraint("length(btrim(nombre)) > 0", name="nombre_no_vacio"),
        CheckConstraint("tope >= 0", name="tope_no_negativo"),
        CheckConstraint("ejecutado >= 0", name="ejecutado_no_negativo"),
        CheckConstraint("ejecutado <= tope", name="ejecutado_dentro_del_tope"),
        Index("ix_rubros_convenio", "convenio_id"),
        Index("ix_rubros_org", "organizacion_id"),
        # Índice compuesto exigido para la búsqueda por Convenio y código.
        Index("ix_rubros_convenio_codigo", "convenio_id", "codigo"),
        {"schema": "fondos"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    convenio_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("fondos.convenios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    codigo: Mapped[str] = mapped_column(String(30), nullable=False)
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    tope: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    ejecutado: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), nullable=False, server_default=text("0")
    )
