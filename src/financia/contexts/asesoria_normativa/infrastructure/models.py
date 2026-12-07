"""Modelos SQLAlchemy 2 de AsesoriaNormativa (`normativa`)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pgvector.sqlalchemy import Vector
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
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class DocumentoFuenteModel(Base):
    __tablename__ = "documentos_fuente"
    __table_args__ = (
        UniqueConstraint("titulo", "version", name="ux_documento_version"),
        CheckConstraint("length(btrim(titulo)) > 0", name="titulo_no_vacio"),
        CheckConstraint("version >= 1", name="version_valida"),
        CheckConstraint(
            "hash_sha256 ~ '^[0-9a-f]{64}$'", name="hash_valido"
        ),
        Index("ix_documentos_vigente_desde", "vigente_desde"),
        {"schema": "normativa"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    titulo: Mapped[str] = mapped_column(String(300), nullable=False)
    tipo_fuente: Mapped[str] = mapped_column(String(50), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    vigente_desde: Mapped[date] = mapped_column(Date, nullable=False)
    hash_sha256: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class FragmentoModel(Base):
    __tablename__ = "fragmentos"
    __table_args__ = (
        UniqueConstraint("documento_fuente_id", "orden", name="ux_fragmento_orden"),
        CheckConstraint("length(btrim(contenido)) > 0", name="contenido_no_vacio"),
        CheckConstraint("orden >= 1", name="orden_valido"),
        Index("ix_fragmentos_documento", "documento_fuente_id"),
        Index(
            "ix_fragmentos_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        {"schema": "normativa"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    documento_fuente_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("normativa.documentos_fuente.id", ondelete="RESTRICT"),
        nullable=False,
    )
    articulo: Mapped[str | None] = mapped_column(String(100), nullable=True)
    seccion: Mapped[str | None] = mapped_column(String(200), nullable=True)
    contenido: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(768), nullable=False)
    orden: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class ConsultaNormativaModel(Base):
    __tablename__ = "consultas_normativas"
    __table_args__ = (
        CheckConstraint(
            "length(btrim(pregunta)) > 0", name="pregunta_no_vacia"
        ),
        CheckConstraint(
            "estado_respuesta IN ('Fundamentada', 'SinFundamento')",
            name="estado_valido",
        ),
        CheckConstraint(
            "umbral_relevancia = 0.750", name="umbral_exacto"
        ),
        CheckConstraint(
            "mejor_puntaje IS NULL OR "
            "(mejor_puntaje >= 0 AND mejor_puntaje <= 1)",
            name="mejor_puntaje_valido",
        ),
        CheckConstraint(
            "("
            "estado_respuesta = 'Fundamentada' "
            "AND mejor_puntaje IS NOT NULL AND mejor_puntaje > 0.750"
            ") OR ("
            "estado_respuesta = 'SinFundamento' "
            "AND (mejor_puntaje IS NULL OR mejor_puntaje <= 0.750)"
            ")",
            name="coherencia_umbral",
        ),
        CheckConstraint("length(btrim(modelo)) > 0", name="modelo_no_vacio"),
        Index("ix_consultas_org_fecha", "organizacion_id", text("created_at DESC")),
        Index("ix_consultas_estado", "estado_respuesta"),
        {"schema": "normativa"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    usuario_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), nullable=True
    )
    pregunta: Mapped[str] = mapped_column(Text, nullable=False)
    respuesta: Mapped[str | None] = mapped_column(Text, nullable=True)
    estado_respuesta: Mapped[str] = mapped_column(String(20), nullable=False)
    umbral_relevancia: Mapped[Decimal] = mapped_column(
        Numeric(4, 3), nullable=False, server_default=text("0.750")
    )
    mejor_puntaje: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4), nullable=True
    )
    modelo: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )


class CitaModel(Base):
    __tablename__ = "citas"
    __table_args__ = (
        UniqueConstraint(
            "consulta_id", "fragmento_id", name="ux_citas_consulta_fragmento"
        ),
        CheckConstraint(
            "version_documento >= 1", name="version_documento_valida"
        ),
        CheckConstraint(
            "puntaje > 0.750 AND puntaje <= 1", name="puntaje_sobre_umbral"
        ),
        Index("ix_citas_consulta", "consulta_id"),
        Index("ix_citas_fragmento", "fragmento_id"),
        {"schema": "normativa"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    consulta_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("normativa.consultas_normativas.id", ondelete="RESTRICT"),
        nullable=False,
    )
    fragmento_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("normativa.fragmentos.id", ondelete="RESTRICT"),
        nullable=False,
    )
    documento_fuente_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), nullable=False
    )
    version_documento: Mapped[int] = mapped_column(Integer, nullable=False)
    articulo: Mapped[str | None] = mapped_column(String(100), nullable=True)
    seccion: Mapped[str | None] = mapped_column(String(200), nullable=True)
    fragmento_texto: Mapped[str] = mapped_column(Text, nullable=False)
    puntaje: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
