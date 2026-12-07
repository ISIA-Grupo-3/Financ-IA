"""Herramienta MCP `registrar_gasto` (RF-03, RF-04, RF-06, RF-07, RF-12, RF-15).

La herramienta crea el Gasto por el API; por defecto queda ``Propuesto`` y se
dispara la extracción. ``confirmar=true`` exige una identidad humana con
``gastos:write`` y ejecuta la Confirmación del API con sus mismas invariantes.
El agente recibe 403 y la API no se llama para confirmar (constitución III).
"""

from __future__ import annotations

import base64
import binascii
from datetime import date
from typing import Annotated, Any, Literal
from uuid import UUID

from mcp.server.fastmcp import Context, FastMCP
from mcp.types import CallToolResult
from pydantic import BaseModel, ConfigDict, Field

from financia_mcp.auth import cabeceras_api
from financia_mcp.client import FinanciaApiClient
from financia_mcp.comun import (
    ErrorMCP,
    error_a_resultado,
    problema_desde_respuesta,
    puede_confirmar,
    resolver_identidad,
    resultado_ok,
)
from financia_mcp.tools._runtime import RuntimeMCP

TAMANO_MAXIMO_SOPORTE = 10_485_760
_VALOR = r"^(0|[1-9][0-9]{0,11})\.[0-9]{2}$"
DESCRIPCION = (
    "Registra un Gasto a partir de los datos y el Soporte. Por defecto lo deja "
    "en estado Propuesto y dispara la extracción; con confirmar=true y una "
    "identidad humana con gastos:write ejecuta la Confirmación con las mismas "
    "invariantes de la API. El agente solo puede usar confirmar=false.\n"
    "Permisos: gastos:propose para confirmar=false; gastos:write para "
    "confirmar=true."
)


class ProveedorEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: Annotated[str, Field(min_length=1, max_length=200)]
    nit: Annotated[str, Field(min_length=1, max_length=20)]


class SoporteEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombreArchivo: Annotated[str, Field(min_length=1, max_length=255)]
    contentType: Literal["application/pdf", "image/jpeg", "image/png"]
    contenidoBase64: Annotated[str, Field(min_length=1)]


def _decodificar_soporte(soporte: SoporteEntrada) -> bytes:
    try:
        contenido = base64.b64decode(
            soporte.contenidoBase64, validate=True
        )
    except (binascii.Error, ValueError) as exc:
        raise ErrorMCP(
            status=422,
            codigo="SOPORTE_INVALIDO",
            title="Soporte inválido",
            detail="El contenidoBase64 del Soporte no es válido.",
        ) from exc
    if not contenido or len(contenido) > TAMANO_MAXIMO_SOPORTE:
        raise ErrorMCP(
            status=422,
            codigo="SOPORTE_INVALIDO",
            title="Soporte inválido",
            detail=(
                "El Soporte debe ser PDF, JPG o PNG y no superar 10 MB."
            ),
        )
    return contenido


def _propuesta(datos: dict[str, Any] | None) -> dict[str, Any] | None:
    if not datos:
        return None
    return {
        "id": datos.get("id"),
        "gastoId": datos.get("gastoId"),
        "modelo": datos.get("modelo"),
        "versionPrompt": datos.get("versionPrompt"),
        "campos": datos.get("campos", []),
        "convenioPropuestoId": datos.get("convenioPropuestoId"),
        "convenioNombre": datos.get("convenioNombre"),
        "rubroPropuestoId": datos.get("rubroPropuestoId"),
        "rubroCodigo": datos.get("rubroCodigo"),
        "rubroNombre": datos.get("rubroNombre"),
        "saldoResultante": datos.get("saldoResultante"),
        "desdeCache": datos.get("desdeCache", False),
        "emitidaAt": datos.get("emitidaAt"),
    }


def registrar(mcp: FastMCP, runtime: RuntimeMCP) -> None:
    @mcp.tool(name="registrar_gasto", description=DESCRIPCION)
    async def registrar_gasto(
        convenioId: UUID,
        valor: Annotated[str, Field(pattern=_VALOR)],
        fechaSoporte: date,
        proveedor: ProveedorEntrada,
        soporte: SoporteEntrada,
        ctx: Context,
        rubroId: UUID | None = None,
        esAdministrativo: bool = False,
        confirmar: bool = False,
        idempotencyKey: Annotated[
            str | None, Field(min_length=1, max_length=100)
        ] = None,
    ) -> CallToolResult:
        try:
            identidad = resolver_identidad(ctx, runtime.settings)
            if confirmar and not puede_confirmar(identidad):
                raise ErrorMCP(
                    status=403,
                    codigo="SIN_PERMISO",
                    title="Sin permiso",
                    detail=(
                        "La Confirmación exige un actor humano con scope "
                        "gastos:write; el agente solo propone "
                        "(constitución III)."
                    ),
                    request_id=identidad.request_id,
                    trace_id=identidad.trace_id,
                )
            contenido = _decodificar_soporte(soporte)
            # El Gasto se crea siempre con el token de servicio de Agente.
            cabeceras = cabeceras_api(identidad, runtime.settings)
            if idempotencyKey is not None:
                cabeceras["Idempotency-Key"] = idempotencyKey
            formulario: dict[str, Any] = {
                "convenioId": str(convenioId),
                "valor": valor,
                "fechaSoporte": fechaSoporte.isoformat(),
                "proveedorNombre": proveedor.nombre,
                "proveedorNit": proveedor.nit,
                "esAdministrativo": (
                    "true" if esAdministrativo else "false"
                ),
            }
            if rubroId is not None:
                formulario["rubroId"] = str(rubroId)
            creacion = await runtime.cliente().solicitar(
                "POST",
                "/api/v1/gastos",
                cabeceras=cabeceras,
                data=formulario,
                files={
                    "soporte": (
                        soporte.nombreArchivo,
                        contenido,
                        soporte.contentType,
                    )
                },
            )
            if creacion.status_code >= 400:
                return error_a_resultado(
                    FinanciaApiClient.error(creacion)
                )
            gasto = creacion.json()
            gasto_id = gasto["id"]

            if confirmar:
                return await _confirmar(
                    runtime=runtime,
                    identidad=identidad,
                    gasto=gasto,
                    solicitud={
                        "rubroId": str(rubroId or gasto.get("rubroId") or ""),
                        "valor": valor,
                        "fechaSoporte": fechaSoporte.isoformat(),
                        "proveedorNombre": proveedor.nombre,
                        "proveedorNit": proveedor.nit,
                        "esAdministrativo": esAdministrativo,
                    },
                    idempotency_key=idempotencyKey,
                )

            propuesta, aviso = await _extraer(
                runtime, identidad, gasto_id
            )
            auditoria = await runtime.auditoria_id(
                identidad,
                entidad="Gasto",
                entidad_id=gasto_id,
                accion="registrar_gasto",
            )
            return resultado_ok(
                {
                    "gastoId": gasto_id,
                    "estado": gasto["estado"],
                    "valor": gasto["valor"],
                    "fechaSoporte": gasto["fechaSoporte"],
                    "propuesta": propuesta,
                    "saldoRubro": None,
                    "registroAuditoriaId": auditoria,
                    "aviso": aviso,
                }
            )
        except ErrorMCP as exc:
            return error_a_resultado(exc)


async def _extraer(
    runtime: RuntimeMCP,
    identidad,  # type: ignore[no-untyped-def]
    gasto_id: str,
) -> tuple[dict[str, Any] | None, str | None]:
    respuesta = await runtime.cliente().solicitar(
        "POST",
        f"/api/v1/gastos/{gasto_id}/propuesta",
        cabeceras=cabeceras_api(identidad, runtime.settings),
    )
    if respuesta.status_code == 503:
        problema = problema_desde_respuesta(respuesta)
        return None, str(problema["detail"])
    if respuesta.status_code >= 400:
        problema = problema_desde_respuesta(respuesta)
        return None, str(problema["detail"])
    return _propuesta(respuesta.json()), None


async def _confirmar(
    *,
    runtime: RuntimeMCP,
    identidad,  # type: ignore[no-untyped-def]
    gasto: dict[str, Any],
    solicitud: dict[str, Any],
    idempotency_key: str | None,
) -> CallToolResult:
    cabeceras = cabeceras_api(
        identidad, runtime.settings, confirmar=True
    )
    if idempotency_key is not None:
        cabeceras["Idempotency-Key"] = idempotency_key
    respuesta = await runtime.cliente().solicitar(
        "POST",
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        cabeceras=cabeceras,
        json=solicitud,
    )
    if respuesta.status_code >= 400:
        return error_a_resultado(FinanciaApiClient.error(respuesta))
    datos = respuesta.json()
    return resultado_ok(
        {
            "gastoId": datos["gastoId"],
            "estado": datos["estado"],
            "valor": datos["valor"],
            "fechaSoporte": datos["fechaSoporte"],
            "propuesta": _propuesta(gasto.get("propuesta")),
            "saldoRubro": datos.get("saldoRubro"),
            "registroAuditoriaId": datos.get("registroAuditoriaId"),
            "aviso": None,
        }
    )
