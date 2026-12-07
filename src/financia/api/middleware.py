"""Middleware de correlación, log de acceso y auditoría transaccional.

``RequestContextMiddleware`` propaga ``request_id``/``trace_id``. El
``AuditoriaMiddleware`` crea la sesión de la petición, serializa las mutaciones
por organización en este proceso y, tras un resultado exitoso, anexa el
``RegistroAuditoria`` y confirma la transacción. Así la bitácora, el cambio de
negocio y el outbox se confirman juntos (INV-AUD-01, AD-03, AD-06).
"""

from __future__ import annotations

import asyncio
import re
import string
from time import perf_counter
from uuid import UUID, uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from financia.api.errors import problema
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    ActorTipo,
    RegistroAuditoria,
)
from financia.contexts.identidad_auditoria.infrastructure.repositories import (
    AuditoriaSqlAlchemyRepository,
)
from financia.shared.domain.errors import CodigoError
from financia.shared.domain.ids import ahora_utc, nuevo_id

_ID_VALIDO = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_MUTANTES = frozenset({"POST", "PUT", "PATCH", "DELETE"})
logger = structlog.get_logger("financia.acceso")


def _id_seguro(valor: str | None) -> str | None:
    if valor and _ID_VALIDO.fullmatch(valor):
        return valor
    return None


def _trace_id(request: Request) -> str:
    traceparent = request.headers.get("traceparent")
    if traceparent:
        partes = traceparent.split("-")
        if (
            len(partes) == 4
            and len(partes[1]) == 32
            and all(caracter in string.hexdigits for caracter in partes[1])
        ):
            return partes[1].lower()
    cabecera = _id_seguro(request.headers.get("X-Trace-ID"))
    return cabecera or uuid4().hex


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Propaga request_id/trace_id y registra una línea JSON por petición."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = _id_seguro(request.headers.get("X-Request-ID")) or uuid4().hex
        trace_id = _trace_id(request)
        request.state.request_id = request_id
        request.state.trace_id = trace_id
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            trace_id=trace_id,
        )

        inicio = perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Trace-ID"] = trace_id
            return response
        finally:
            latencia_ms = round((perf_counter() - inicio) * 1000, 2)
            # Solo metadatos de la petición: nunca cuerpo, cabeceras de
            # autorización, query string ni contenido de documentos.
            logger.info(
                "http_request",
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                latency_ms=latencia_ms,
                request_id=request_id,
                trace_id=trace_id,
            )
            structlog.contextvars.clear_contextvars()


class AuditoriaMiddleware(BaseHTTPMiddleware):
    """Sesión por request, commit transaccional y anexado de la bitácora."""

    _locks: dict[tuple[int, UUID], asyncio.Lock] = {}

    @classmethod
    def _lock(cls, organizacion_id: UUID) -> asyncio.Lock:
        clave = (id(asyncio.get_running_loop()), organizacion_id)
        return cls._locks.setdefault(clave, asyncio.Lock())

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        organizacion_id: UUID | None = None
        valor_org = request.headers.get("X-Organizacion-Id")
        if valor_org:
            try:
                organizacion_id = UUID(valor_org)
            except ValueError:
                organizacion_id = None

        lock = (
            self._lock(organizacion_id)
            if request.method in _MUTANTES and organizacion_id is not None
            else None
        )
        if lock is not None:
            await lock.acquire()

        session = request.app.state.sessionmaker()
        request.state.db_session = session
        try:
            try:
                response = await call_next(request)
            except Exception:
                await session.rollback()
                raise

            try:
                if response.status_code < 400:
                    await self._anexar_auditoria(request, session)
                    await session.commit()
                else:
                    await session.rollback()
                return response
            except Exception as exc:
                await session.rollback()
                # No se registra el mensaje: podría contener datos del cuerpo.
                logger.exception(
                    "error_commit_transaccion",
                    error_type=type(exc).__name__,
                )
                return problema(
                    request,
                    status=500,
                    codigo=CodigoError.ERROR_INTERNO,
                    title="Error interno",
                    detail=(
                        "Ocurrió un error interno al confirmar la transacción."
                    ),
                )
        finally:
            await session.close()
            if lock is not None:
                lock.release()

    @staticmethod
    async def _anexar_auditoria(request: Request, session) -> None:
        if request.method not in _MUTANTES:
            return
        resumen = getattr(request.state, "auditoria_resumen", None)
        if not resumen:
            return
        actor = getattr(request.state, "actor", None)
        if actor is None:
            return
        registro = RegistroAuditoria(
            id=resumen.get("id") or nuevo_id(),
            organizacion_id=actor.organizacion_id,
            usuario_id=actor.usuario_id,
            actor_tipo=ActorTipo(actor.actor_tipo),
            accion=resumen["accion"],
            entidad=resumen["entidad"],
            entidad_id=resumen["entidad_id"],
            cambios=resumen.get("cambios", {}),
            request_id=actor.request_id,
            trace_id=actor.trace_id,
            ocurrido_at=ahora_utc(),
        )
        await AuditoriaSqlAlchemyRepository(session).anexar(registro)
