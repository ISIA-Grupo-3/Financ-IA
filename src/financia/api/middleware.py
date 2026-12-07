"""Middleware de correlación y log de acceso sin cuerpos ni PII."""

from __future__ import annotations

import re
import string
from time import perf_counter
from uuid import uuid4

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

_ID_VALIDO = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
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
