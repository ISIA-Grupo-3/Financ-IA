"""Idempotencia por organización (AD-05, NFR-06, NFR-11).

La clave se delimita por organización y endpoint. Una repetición con el mismo
cuerpo devuelve la respuesta original; con otro cuerpo devuelve
``RECURSO_DUPLICADO`` (409), tal como declara ``contracts/openapi.yaml``.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from financia.shared.domain.errors import RecursoDuplicadoError
from financia.shared.domain.ids import ahora_utc, nuevo_id
from financia.shared.infrastructure.models import IdempotencyKeyModel


@dataclass(frozen=True, slots=True)
class RespuestaIdempotente:
    """Respuesta almacenada de una operación ya ejecutada."""

    status: int
    body: dict[str, Any]


def hash_solicitud(payload: Any) -> str:
    """SHA-256 de una representación estable del cuerpo de la solicitud."""

    normalizado = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(normalizado.encode("utf-8")).hexdigest()


class IdempotencyService:
    """Adaptador de ``shared.idempotency_keys``."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def buscar(
        self,
        *,
        organizacion_id: UUID,
        clave: str,
        endpoint: str,
        request_hash: str,
    ) -> RespuestaIdempotente | None:
        modelo = (
            await self._session.execute(
                select(IdempotencyKeyModel).where(
                    IdempotencyKeyModel.organizacion_id == organizacion_id,
                    IdempotencyKeyModel.clave == clave,
                    IdempotencyKeyModel.endpoint == endpoint,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        if modelo.expires_at <= ahora_utc():
            await self._session.execute(
                delete(IdempotencyKeyModel).where(
                    IdempotencyKeyModel.id == modelo.id
                )
            )
            return None
        if modelo.request_hash != request_hash:
            raise RecursoDuplicadoError(
                "La Idempotency-Key ya se usó con un cuerpo distinto."
            )
        return RespuestaIdempotente(
            status=modelo.response_status,
            body=dict(modelo.response_body),
        )

    async def guardar(
        self,
        *,
        organizacion_id: UUID,
        usuario_id: UUID,
        clave: str,
        endpoint: str,
        request_hash: str,
        status: int,
        body: dict[str, Any],
    ) -> None:
        self._session.add(
            IdempotencyKeyModel(
                id=nuevo_id(),
                organizacion_id=organizacion_id,
                usuario_id=usuario_id,
                clave=clave,
                endpoint=endpoint,
                request_hash=request_hash,
                response_status=status,
                response_body=body,
            )
        )
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise RecursoDuplicadoError(
                "La Idempotency-Key ya fue registrada por otra transacción."
            ) from exc
