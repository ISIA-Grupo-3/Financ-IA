"""Auditoría, aislamiento multi-tenant y permisos (RF-13, NFR-10)."""

from __future__ import annotations

import os
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import update

from financia.contexts.asistencia_ia.infrastructure.models import (
    PropuestaCampoModel,
    PropuestaExtraccionModel,
)
from financia.contexts.ejecucion_gastos.infrastructure.models import GastoModel
from financia.shared.domain.ids import nuevo_id
from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    cabeceras_agente,
    crear_convenio,
    crear_donante,
    crear_gasto,
)


async def _escenario(cliente_api, headers):
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api, headers, donante_id=donante["id"]
    )
    rubro = convenio["rubros"][0]
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )
    return donante, convenio, rubro, gasto


@pytest.mark.rf("RF-13")
async def test_rf13_confirmacion_deja_registro_de_quien_cuando_y_que_cambio(
    cliente_api,
    fabrica_sesiones,
) -> None:
    """Escenario: Auditar quién, cuándo y qué cambió"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante, convenio, rubro, gasto = await _escenario(cliente_api, headers)
    assert donante["id"]

    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={
            **headers,
            "Idempotency-Key": "aud-1",
            "X-Request-ID": "req-auditoria-1",
        },
        json={"rubroId": rubro["id"]},
    )
    assert confirmacion.status_code == 200, confirmacion.text
    registro_id = confirmacion.json()["registroAuditoriaId"]

    consulta = await cliente_api.get(
        "/api/v1/auditoria",
        headers=headers,
        params={
            "entidad": "Gasto",
            "entidadId": gasto["id"],
            "accion": "confirmar_gasto",
        },
    )
    assert consulta.status_code == 200, consulta.text
    cuerpo = consulta.json()
    assert cuerpo["total"] == 1
    registro = cuerpo["items"][0]
    assert registro["id"] == registro_id
    assert registro["accion"] == "confirmar_gasto"
    assert registro["entidad"] == "Gasto"
    assert registro["entidadId"] == gasto["id"]
    assert registro["actorTipo"] == "Humano"
    assert registro["usuarioId"] == headers["X-User-Id"]
    assert registro["requestId"] == "req-auditoria-1"
    assert registro["traceId"] == confirmacion.headers["X-Trace-ID"]
    assert registro["cambios"]["estado"] == "Confirmado"
    assert registro["cambios"]["estadoAnterior"] == "Propuesto"
    assert registro["cambios"]["valor"] == "1000000.00"

    detalle = await cliente_api.get(
        f"/api/v1/auditoria/{registro_id}", headers=headers
    )
    assert detalle.status_code == 200
    assert detalle.json()["accion"] == "confirmar_gasto"


@pytest.mark.rf("RF-13")
async def test_rf13_auditoria_incluye_la_propuesta_del_agente(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Auditar la propuesta del agente"""
    organizacion_id, usuario_id = await sembrar_identidad(fabrica_sesiones)
    headers = cabeceras(organizacion_id, usuario_id)
    _, _, rubro, gasto = await _escenario(cliente_api, headers)

    propuesta_id = nuevo_id()
    async with fabrica_sesiones() as session:
        session.add(
            PropuestaExtraccionModel(
                id=propuesta_id,
                organizacion_id=organizacion_id,
                gasto_id=gasto["id"],
                modelo="gemini-3.5-flash-lite",
                version_prompt="extraccion@1.0.0",
                convenio_propuesto_id=gasto["convenioId"],
                rubro_propuesto_id=rubro["id"],
                saldo_resultante=Decimal("9000000.00"),
                emitida_at=datetime(2026, 6, 1, tzinfo=UTC),
            )
        )
        await session.flush()
        session.add(
            PropuestaCampoModel(
                id=nuevo_id(),
                organizacion_id=organizacion_id,
                propuesta_id=propuesta_id,
                campo="valor",
                valor="1000000.00",
                confianza=Decimal("0.990"),
            )
        )
        await session.execute(
            update(GastoModel)
            .where(GastoModel.id == gasto["id"])
            .values(propuesta_id=propuesta_id)
        )
        await session.commit()

    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "aud-propuesta"},
        json={"rubroId": rubro["id"]},
    )
    assert confirmacion.status_code == 200, confirmacion.text

    consulta = await cliente_api.get(
        "/api/v1/auditoria",
        headers=headers,
        params={
            "entidad": "Gasto",
            "entidadId": gasto["id"],
            "accion": "confirmar_gasto",
        },
    )
    cambios = consulta.json()["items"][0]["cambios"]
    assert cambios["propuesta"]["propuestaId"] == str(propuesta_id)
    assert cambios["propuesta"]["modelo"] == "gemini-3.5-flash-lite"
    assert cambios["propuesta"]["campos"][0]["campo"] == "valor"


@pytest.mark.rf("RF-13")
async def test_rf13_bitacora_no_admite_put_patch_delete(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    for metodo in ("put", "patch", "delete"):
        respuesta = await getattr(cliente_api, metodo)(
            "/api/v1/auditoria", headers=headers
        )
        assert respuesta.status_code == 405
        assert respuesta.headers["content-type"].startswith(
            "application/problem+json"
        )


@pytest.mark.nfr("NFR-10")
async def test_nfr10_una_organizacion_no_ve_datos_de_otra(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Aislamiento de datos entre organizaciones"""
    headers_a = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    headers_b = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante, convenio, rubro, gasto = await _escenario(cliente_api, headers_a)
    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers_a, "Idempotency-Key": "aislamiento"},
        json={"rubroId": rubro["id"]},
    )
    registro_id = confirmacion.json()["registroAuditoriaId"]

    assert (
        await cliente_api.get(
            f"/api/v1/donantes/{donante['id']}", headers=headers_b
        )
    ).status_code == 404
    assert (
        await cliente_api.get(
            f"/api/v1/convenios/{convenio['id']}", headers=headers_b
        )
    ).status_code == 404
    assert (
        await cliente_api.get(
            f"/api/v1/gastos/{gasto['id']}", headers=headers_b
        )
    ).status_code == 404
    assert (
        await cliente_api.get(
            f"/api/v1/auditoria/{registro_id}", headers=headers_b
        )
    ).status_code == 404

    listado = await cliente_api.get("/api/v1/auditoria", headers=headers_b)
    assert listado.status_code == 200
    assert listado.json()["total"] == 0
    gastos_b = await cliente_api.get("/api/v1/gastos", headers=headers_b)
    assert gastos_b.status_code == 200
    assert gastos_b.json()["total"] == 0


@pytest.mark.nfr("NFR-10")
async def test_nfr10_sin_cabeceras_devuelve_401(cliente_api) -> None:
    respuesta = await cliente_api.get("/api/v1/donantes")
    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "NO_AUTENTICADO"


@pytest.mark.nfr("NFR-10")
async def test_nfr10_agente_no_puede_confirmar(
    cliente_api, fabrica_sesiones
) -> None:
    organizacion_id, usuario_id = await sembrar_identidad(fabrica_sesiones)
    headers = cabeceras(organizacion_id, usuario_id)
    _, _, rubro, gasto = await _escenario(cliente_api, headers)
    token = os.environ["FINANCIA_SERVICE_TOKEN"]
    headers_agente = cabeceras_agente(
        organizacion_id, headers["X-User-Id"], token
    )

    lectura = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers_agente
    )
    assert lectura.status_code == 200

    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers_agente, "Idempotency-Key": "agente"},
        json={"rubroId": rubro["id"]},
    )
    assert confirmacion.status_code == 403
    assert confirmacion.json()["codigo"] == "SIN_PERMISO"
