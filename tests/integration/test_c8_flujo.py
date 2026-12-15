"""Integración del flujo del agente en POST /asistente/flujo (C8)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    nit_valido,
)

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "soportes"


def _archivo() -> tuple[str, bytes, str]:
    return (
        "factura-materiales.pdf",
        (_FIXTURES / "factura-materiales.pdf").read_bytes(),
        "application/pdf",
    )


async def _crear_gasto(cliente, headers, convenio, rubro, valor="500000.00"):
    respuesta = await cliente.post(
        "/api/v1/soportes",
        headers=headers,
        data={
            "convenioId": convenio["id"],
            "rubroId": rubro["id"],
            "valor": valor,
            "fechaSoporte": "2026-06-15",
            "proveedorNombre": "Proveedor de prueba",
            "proveedorNit": nit_valido("830114539"),
            "esAdministrativo": "false",
        },
        files={"soporte": _archivo()},
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


@pytest.mark.rf("RF-04")
@pytest.mark.rf("RF-05")
async def test_rf04_rf05_flujo_termina_esperando_confirmacion_humana(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="6000000.00",
        tope="6000000.00",
    )
    rubro = convenio["rubros"][0]
    gasto = await _crear_gasto(cliente_api, headers, convenio, rubro)

    respuesta = await cliente_api.post(
        "/api/v1/asistente/flujo",
        headers=headers,
        json={"gastoId": gasto["id"]},
    )

    assert respuesta.status_code == 200, respuesta.text
    resultado = respuesta.json()
    assert resultado["estado"] == "EsperandoConfirmacionHumana"
    assert resultado["requiereConfirmacionHumana"] is True
    assert resultado["codigo"] is None
    assert [paso["paso"] for paso in resultado["pasos"]] == [
        "leer_soporte",
        "extraer",
        "proponer_imputacion",
        "verificar_saldo",
        "pedir_confirmacion_humana",
    ]
    assert all(
        paso["estado"] == "Completado" for paso in resultado["pasos"]
    )
    assert resultado["propuesta"]["rubroCodigo"] == "MAT"
    assert resultado["propuesta"]["saldoResultante"] == "5500000.00"
    assert resultado["saldoRubro"]["saldoDisponible"] == "6000000.00"

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["estado"] == "Propuesto"
    assert consulta.json()["propuestaId"] == resultado["propuesta"]["id"]

    auditoria = await cliente_api.get(
        "/api/v1/auditoria",
        headers=headers,
        params={
            "entidad": "PropuestaExtraccion",
            "accion": "proponer_imputacion",
        },
    )
    assert auditoria.status_code == 200
    assert auditoria.json()["total"] >= 1
    cambios = auditoria.json()["items"][0]["cambios"]
    assert cambios["efectoContable"] == "ninguno"
    assert cambios["flujoId"] == resultado["flujoId"]


@pytest.mark.rf("RF-07")
async def test_rf07_flujo_bloquea_sobre_ejecucion_sin_confirmar(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="100000.00",
        tope="100000.00",
    )
    rubro = convenio["rubros"][0]
    gasto = await _crear_gasto(
        cliente_api, headers, convenio, rubro, valor="500000.00"
    )

    respuesta = await cliente_api.post(
        "/api/v1/asistente/flujo",
        headers=headers,
        json={"gastoId": gasto["id"]},
    )

    assert respuesta.status_code == 200, respuesta.text
    resultado = respuesta.json()
    assert resultado["estado"] == "Bloqueado"
    assert resultado["codigo"] == "SOBRE_EJECUCION"
    assert resultado["requiereConfirmacionHumana"] is False
    assert resultado["pasos"][-1]["estado"] == "Fallido"

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["estado"] == "Propuesto"
    assert consulta.json()["confirmadoAt"] is None


@pytest.mark.rf("RF-06")
async def test_rf06_flujo_no_acepta_un_gasto_ya_confirmado(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="6000000.00",
        tope="6000000.00",
    )
    rubro = convenio["rubros"][0]
    gasto = await _crear_gasto(cliente_api, headers, convenio, rubro)
    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers=headers,
        json={"rubroId": rubro["id"]},
    )
    assert confirmacion.status_code == 200, confirmacion.text

    respuesta = await cliente_api.post(
        "/api/v1/asistente/flujo",
        headers=headers,
        json={"gastoId": gasto["id"]},
    )

    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "GASTO_CONFIRMADO_INMUTABLE"
