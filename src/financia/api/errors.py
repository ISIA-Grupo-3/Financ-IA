"""Manejadores centralizados de errores en Problem Details (RFC 9457)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from financia.shared.domain.errors import CodigoError, FinanciaError

logger = structlog.get_logger("financia.errores")

_SLUGS: dict[CodigoError, str] = {
    CodigoError.SOBRE_EJECUCION: "sobre-ejecucion",
    CodigoError.FUERA_DE_VIGENCIA: "fuera-de-vigencia",
    CodigoError.LIMITE_ADMINISTRATIVO: "limite-administrativo",
    CodigoError.SOPORTE_INVALIDO: "soporte-invalido",
    CodigoError.GASTO_CONFIRMADO_INMUTABLE: "gasto-confirmado-inmutable",
    CodigoError.SOLICITUD_INVALIDA: "solicitud-invalida",
    CodigoError.RECURSO_DUPLICADO: "recurso-duplicado",
    CodigoError.NO_ENCONTRADO: "no-encontrado",
    CodigoError.NO_AUTENTICADO: "no-autenticado",
    CodigoError.SIN_PERMISO: "sin-permiso",
    CodigoError.CONFLICTO_CONCURRENCIA: "conflicto-concurrencia",
    CodigoError.LLM_NO_DISPONIBLE: "llm-no-disponible",
    CodigoError.DEPENDENCIA_NO_DISPONIBLE: "dependencia-no-disponible",
    CodigoError.ERROR_INTERNO: "error-interno",
}


def _identificador(request: Request, nombre: str) -> str:
    return getattr(request.state, nombre, None) or "-"


def problema(
    request: Request,
    *,
    status: int,
    codigo: CodigoError,
    title: str,
    detail: str,
    errors: Iterable[dict[str, str]] | None = None,
) -> JSONResponse:
    """Construye una respuesta application/problem+json."""

    cuerpo: dict[str, Any] = {
        "type": f"https://financia.example/problems/{_SLUGS[codigo]}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "codigo": codigo.value,
        "request_id": _identificador(request, "request_id"),
        "trace_id": _identificador(request, "trace_id"),
    }
    if errors is not None:
        cuerpo["errors"] = list(errors)
    return JSONResponse(
        status_code=status,
        content=cuerpo,
        media_type="application/problem+json",
    )


async def _manejar_financia_error(
    request: Request, exc: Exception
) -> JSONResponse:
    assert isinstance(exc, FinanciaError)
    return problema(
        request,
        status=exc.status_code,
        codigo=exc.codigo,
        title=exc.title,
        detail=exc.detail,
    )


async def _manejar_http_error(
    request: Request, exc: Exception
) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    status = exc.status_code
    if status == 404:
        codigo, title, detail = (
            CodigoError.NO_ENCONTRADO,
            "Recurso no encontrado",
            "No existe el recurso solicitado.",
        )
    elif status == 401:
        codigo, title, detail = (
            CodigoError.NO_AUTENTICADO,
            "No autenticado",
            "Se requiere un token válido para esta operación.",
        )
    elif status == 403:
        codigo, title, detail = (
            CodigoError.SIN_PERMISO,
            "Sin permiso",
            "El rol o scope no permite esta operación.",
        )
    elif status >= 500:
        codigo, title, detail = (
            CodigoError.ERROR_INTERNO,
            "Error interno",
            "Ocurrió un error interno al procesar la solicitud.",
        )
    else:
        codigo, title, detail = (
            CodigoError.SOLICITUD_INVALIDA,
            "Solicitud inválida",
            "La solicitud no es válida para esta operación.",
        )
    return problema(
        request,
        status=status,
        codigo=codigo,
        title=title,
        detail=detail,
    )


async def _manejar_validacion(
    request: Request, exc: Exception
) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errores: list[dict[str, str]] = []
    for error in exc.errors():
        ubicacion = [
            str(parte)
            for parte in error.get("loc", ())
            if parte not in ("body", "query", "path")
        ]
        errores.append(
            {
                "field": ".".join(ubicacion) or "solicitud",
                "message": str(error.get("msg", "Valor inválido")),
            }
        )
    return problema(
        request,
        status=422,
        codigo=CodigoError.SOLICITUD_INVALIDA,
        title="Solicitud inválida",
        detail="Uno o más campos de la solicitud no son válidos.",
        errors=errores,
    )


async def _manejar_no_controlado(request: Request, exc: Exception) -> JSONResponse:
    # No se registra el mensaje de la excepción: podría contener datos de la
    # conexión o contenido de documentos.
    logger.exception(
        "excepcion_no_controlada",
        error_type=type(exc).__name__,
    )
    return problema(
        request,
        status=500,
        codigo=CodigoError.ERROR_INTERNO,
        title="Error interno",
        detail="Ocurrió un error interno al procesar la solicitud.",
    )


def registrar_manejadores(app: FastAPI) -> None:
    app.add_exception_handler(FinanciaError, _manejar_financia_error)
    app.add_exception_handler(StarletteHTTPException, _manejar_http_error)
    app.add_exception_handler(RequestValidationError, _manejar_validacion)
    app.add_exception_handler(Exception, _manejar_no_controlado)
