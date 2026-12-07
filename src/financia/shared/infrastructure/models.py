"""Tablas técnicas del esquema `shared` (data-model.md §10).

No son agregados de negocio: soportan idempotencia, outbox y deduplicación de
consumidores. Todas llevan `organizacion_id` cuando representan datos de un
tenant.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from financia.shared.infrastructure.orm import Base


class IdempotencyKeyModel(Base):
    __tablename__ = "idempotency_keys"
    __table_args__ = (
        UniqueConstraint(
            "organizacion_id", "clave", name="ux_idempotency_org_clave"
        ),
        CheckConstraint("length(btrim(clave)) > 0", name="clave_no_vacia"),
        CheckConstraint(
            "response_status BETWEEN 100 AND 599", name="estado_valido"
        ),
        Index("ix_idempotency_expira", "expires_at"),
        {"schema": "shared"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    usuario_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    clave: Mapped[str] = mapped_column(String(100), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(200), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_status: Mapped[int] = mapped_column(Integer, nullable=False)
    response_body: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("now() + interval '24 hours'"),
    )


class OutboxEventoModel(Base):
    __tablename__ = "outbox_eventos"
    __table_args__ = (
        UniqueConstraint("event_id", name="ux_outbox_event_id"),
        CheckConstraint(
            "event_type IN ('GastoConfirmado', 'PropuestaEmitida')",
            name="tipo_evento_valido",
        ),
        CheckConstraint("event_version >= 1", name="version_evento_valida"),
        CheckConstraint("attempts >= 0", name="intentos_no_negativos"),
        Index("ix_outbox_pendientes", "published_at", "occurred_at"),
        {"schema": "shared"},
    )

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    event_version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    aggregate_type: Mapped[str] = mapped_column(String(50), nullable=False)
    aggregate_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class EventoConsumidoModel(Base):
    __tablename__ = "eventos_consumidos"
    __table_args__ = (
        Index("ix_eventos_consumidos_org", "organizacion_id"),
        {"schema": "shared"},
    )

    consumer: Mapped[str] = mapped_column(String(50), primary_key=True)
    event_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True
    )
    organizacion_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    consumed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
