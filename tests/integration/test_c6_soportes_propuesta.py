"""Integración de carga de Soporte y Propuesta sin confirmar (RF-03/04/05)."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.llm_errors import (
    ProveedorNoDisponibleError,
)
from financia.contexts.asistencia_ia.infrastructure.circuit_breaker import (
    CircuitBreaker,
)
from financia.contexts.asistencia_ia.infrastructure.extraction_cache import (
    ExtractionCache,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.contexts.asistencia_ia.infrastructure.resilient_provider import (
    ResilientProvider,
)
from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    nit_valido,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "soportes"


def _archivo(nombre: str, content_type: str) -> tuple[str, bytes, str]:
    return (nombre, (_FIXTURES / nombre).read_bytes(), content_type)


async def _crear_gasto_desde_soporte(
    cliente,
    headers,
    *,
    convenio_id: str,
    rubro_id: str | None = None,
    valor: str = "500000.00",
    fecha_soporte: str = "2026-06-15",
    nombre: str = "factura-materiales.pdf",
    content_type: str = "application/pdf",
):
    datos = {
        "convenioId": convenio_id,
        "valor": valor,
        "fechaSoporte": fecha_soporte,
        "proveedorNombre": "Proveedor de prueba",
        "proveedorNit": nit_valido("830114539"),
        "esAdministrativo": "false",
    }
    if rubro_id is not None:
        datos["rubroId"] = rubro_id
    return await cliente.post(
        "/api/v1/soportes",
        headers=headers,
        data=datos,
        files={"soporte": _archivo(nombre, content_type)},
    )


async def _convenio(cliente, headers, **kwargs):
    donante = await crear_donante(cliente, headers)
    convenio = await crear_convenio(
        cliente, headers, donante_id=donante["id"], **kwargs
    )
    return convenio, convenio["rubros"][0]


@pytest.mark.rf("RF-03")
async def test_rf03_rf04_documenta_rutas_c6(
    cliente_api, fabrica_sesiones
) -> None:
    esquema = await cliente_api.get("/openapi.json")
    assert esquema.status_code == 200
    rutas = esquema.json()["paths"]
    assert "/api/v1/soportes" in rutas
    assert "/api/v1/gastos/{gastoId}/propuesta" in rutas


@pytest.mark.rf("RF-03")
async def test_rf03_soporte_pdf_crea_gasto_propuesto(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Cargar soporte PDF y crear gasto Propuesto"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(cliente_api, headers)

    respuesta = await _crear_gasto_desde_soporte(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )

    assert respuesta.status_code == 201, respuesta.text
    gasto = respuesta.json()
    assert gasto["estado"] == "Propuesto"
    assert gasto["soporte"]["contentType"] == "application/pdf"
    assert gasto["soporte"]["tamanoBytes"] > 0
    assert len(gasto["soporte"]["hashSha256"]) == 64
    assert gasto["propuesta"] is None


@pytest.mark.rf("RF-03")
async def test_rf03_soporte_tipo_invalido_devuelve_soporte_invalido(
    cliente_api, fabrica_sesiones,
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(cliente_api, headers)

    respuesta = await cliente_api.post(
        "/api/v1/soportes",
        headers=headers,
        data={
            "convenioId": convenio["id"],
            "rubroId": rubro["id"],
            "valor": "500000.00",
            "fechaSoporte": "2026-06-15",
            "proveedorNombre": "Proveedor de prueba",
            "proveedorNit": nit_valido("830114539"),
        },
        files={"soporte": ("factura.txt", b"no soy un soporte", "text/plain")},
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "SOPORTE_INVALIDO"


@pytest.mark.rf("RF-03")
async def test_rf03_soporte_mayor_a_10_mb_devuelve_soporte_invalido(
    cliente_api, fabrica_sesiones,
) -> None:
    """Escenario: Rechazar soporte que excede 10 MB o tiene formato no permitido"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(cliente_api, headers)

    respuesta = await cliente_api.post(
        "/api/v1/soportes",
        headers=headers,
        data={
            "convenioId": convenio["id"],
            "rubroId": rubro["id"],
            "valor": "500000.00",
            "fechaSoporte": "2026-06-15",
            "proveedorNombre": "Proveedor de prueba",
            "proveedorNit": nit_valido("830114539"),
        },
        files={
            "soporte": (
                "factura-grande.pdf",
                b"x" * 10_485_761,
                "application/pdf",
            )
        },
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "SOPORTE_INVALIDO"


@pytest.mark.rf("RF-04")
@pytest.mark.rf("RF-05")
async def test_rf04_rf05_propuesta_con_saldo_resultante_sin_confirmar(
    cliente_api, fabrica_sesiones,
) -> None:
    """Escenario: Proponer convenio y rubro con saldo resultante

    Escenario: La propuesta no cambia el saldo hasta la confirmación
    """
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(
        cliente_api,
        headers,
        monto="6000000.00",
        tope="6000000.00",
    )
    alta = await _crear_gasto_desde_soporte(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )
    assert alta.status_code == 201, alta.text
    gasto = alta.json()

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/propuesta",
        headers=headers,
    )

    assert respuesta.status_code == 200, respuesta.text
    propuesta = respuesta.json()
    assert propuesta["gastoId"] == gasto["id"]
    assert propuesta["modelo"] == "simulado-determinista"
    assert propuesta["versionPrompt"] == "extraccion@1.0.0"
    assert propuesta["convenioPropuestoId"] == convenio["id"]
    assert propuesta["convenioNombre"] == "Convenio de prueba"
    assert propuesta["rubroPropuestoId"] == rubro["id"]
    assert propuesta["rubroCodigo"] == "MAT"
    assert propuesta["saldoResultante"] == "5500000.00"
    # La caché por sha256 puede servir el mismo fixture entre corridas.
    assert isinstance(propuesta["desdeCache"], bool)
    assert len(propuesta["campos"]) == 5
    campos = {campo["campo"]: campo for campo in propuesta["campos"]}
    assert set(campos) == {"proveedor", "nit", "fecha", "valor", "items"}
    assert campos["nit"]["valor"] == "9001234566"
    assert campos["valor"]["valor"] == "500000.00"
    assert campos["fecha"]["requiereRevision"] is False
    assert all(0 <= campo["confianza"] <= 1 for campo in propuesta["campos"])

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["estado"] == "Propuesto"
    assert consulta.json()["propuestaId"] == propuesta["id"]

    saldo = await cliente_api.get(
        f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
        headers=headers,
    )
    assert saldo.json()["ejecutado"] == "0.00"
    assert saldo.json()["saldoDisponible"] == "6000000.00"
    assert saldo.json()["version"] == 0

    auditoria = await cliente_api.get(
        "/api/v1/auditoria",
        headers=headers,
        params={
            "entidad": "PropuestaExtraccion",
            "accion": "proponer_imputacion",
        },
    )
    assert auditoria.status_code == 200
    assert auditoria.json()["total"] == 1
    assert (
        auditoria.json()["items"][0]["cambios"]["efectoContable"]
        == "ninguno"
    )


@pytest.mark.rf("RF-04")
async def test_rf04_extraccion_aceptada_y_persistida(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(cliente_api, headers)
    alta = await _crear_gasto_desde_soporte(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )
    assert alta.status_code == 201, alta.text
    gasto = alta.json()

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/extraccion",
        headers=headers,
    )

    assert respuesta.status_code == 202, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["gastoId"] == gasto["id"]
    assert cuerpo["estadoExtraccion"] == "Emitida"
    assert cuerpo["propuesta"]["gastoId"] == gasto["id"]
    assert len(cuerpo["propuesta"]["campos"]) == 5

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["estado"] == "Propuesto"
    assert consulta.json()["propuestaId"] == cuerpo["propuesta"]["id"]


class _ProveedorQueNoDebeLlamarse:
    proveedor = "circuito-abierto"
    modelo = "gemini-3.5-flash-lite"
    version_prompt = "extraccion@1.0.0"
    prompt_hash = "c" * 64

    def __init__(self) -> None:
        self.llamadas = 0

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        self.llamadas += 1
        raise ProveedorNoDisponibleError("No debe llamarse con circuito abierto")


@pytest.mark.nfr("NFR-06")
async def test_nfr06_api_avisa_menos_de_1s_con_circuito_abierto(
    cliente_api, fabrica_sesiones, app_api, tmp_path
) -> None:
    """Escenario: Degradación con aviso y registro manual disponible"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(cliente_api, headers)
    alta = await _crear_gasto_desde_soporte(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )
    gasto = alta.json()

    breaker = CircuitBreaker()
    for _ in range(5):
        await breaker.registrar_fallo()
    proveedor = _ProveedorQueNoDebeLlamarse()
    app_api.state.llm_provider = ResilientProvider(
        proveedor=proveedor,
        cache=ExtractionCache(tmp_path / "cache"),
        logger=LLMCallLogger(tmp_path / "llm-calls.jsonl"),
        breaker=breaker,
    )

    inicio = time.perf_counter()
    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/propuesta", headers=headers
    )
    aviso_ms = (time.perf_counter() - inicio) * 1000

    assert aviso_ms < 1000
    assert respuesta.status_code == 503
    assert respuesta.json()["codigo"] == "LLM_NO_DISPONIBLE"
    assert proveedor.llamadas == 0
    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["estado"] == "Propuesto"
    assert consulta.json()["propuestaId"] is None


@pytest.mark.rf("RF-05")
async def test_rf05_segunda_propuesta_reutiliza_la_existente(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio(cliente_api, headers)
    alta = await _crear_gasto_desde_soporte(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )
    gasto = alta.json()

    primera = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/propuesta", headers=headers
    )
    segunda = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/propuesta", headers=headers
    )

    assert primera.status_code == 200
    assert segunda.status_code == 200
    assert primera.json()["id"] == segunda.json()["id"]
