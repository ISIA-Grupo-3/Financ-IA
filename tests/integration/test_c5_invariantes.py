"""Integración de INV-CON-02/03/04 y anulación (RF-07, RF-14, RF-15)."""

from __future__ import annotations

import pytest

from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    crear_gasto,
)


async def _convenio_y_rubro(cliente_api, headers, **kwargs):
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api, headers, donante_id=donante["id"], **kwargs
    )
    return convenio, convenio["rubros"][0]


@pytest.mark.rf("RF-07")
async def test_rf07_sobre_ejecucion_revierte_y_devuelve_409(
    cliente_api,
    fabrica_sesiones,
) -> None:
    """Escenario: Bloquear la sobre-ejecución de un rubro"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(
        cliente_api, headers, monto="1000000.00", tope="1000000.00"
    )
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        valor="1000001.00",
    )

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "sobre-ejecucion"},
        json={"rubroId": rubro["id"]},
    )
    assert respuesta.status_code == 409
    assert respuesta.headers["content-type"].startswith(
        "application/problem+json"
    )
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == "SOBRE_EJECUCION"
    assert cuerpo["request_id"]
    assert cuerpo["trace_id"]

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["estado"] == "Propuesto"

    saldo = await cliente_api.get(
        f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
        headers=headers,
    )
    assert saldo.json()["ejecutado"] == "0.00"
    assert saldo.json()["version"] == 0


@pytest.mark.rf("RF-07")
async def test_rf07_fecha_fuera_de_vigencia_devuelve_422(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Bloquear gasto cuya fecha del soporte está fuera de vigencia"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(cliente_api, headers)
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        fecha_soporte="2025-12-31",
    )

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "fuera-vigencia"},
        json={"rubroId": rubro["id"]},
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "FUERA_DE_VIGENCIA"


@pytest.mark.rf("RF-07")
async def test_rf07_borde_exacto_de_vigencia_es_aceptado(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(cliente_api, headers)
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        fecha_soporte="2026-01-01",
    )

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "borde-vigencia"},
        json={"rubroId": rubro["id"]},
    )
    assert respuesta.status_code == 200, respuesta.text


@pytest.mark.rf("RF-15")
async def test_rf15_limite_administrativo_superado_devuelve_422(
    cliente_api,
    fabrica_sesiones,
) -> None:
    """Escenario: Bloquear gasto administrativo que supera el porcentaje pactado"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(
        cliente_api, headers, monto="1000000.00", tope="1000000.00"
    )
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        valor="100001.00",
        es_administrativo=True,
    )

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "limite-admin"},
        json={"rubroId": rubro["id"]},
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "LIMITE_ADMINISTRATIVO"


@pytest.mark.rf("RF-15")
async def test_rf15_borde_exacto_administrativo_es_aceptado(
    cliente_api,
    fabrica_sesiones,
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(
        cliente_api, headers, monto="1000000.00", tope="1000000.00"
    )
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        valor="100000.00",
        es_administrativo=True,
    )

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "borde-admin"},
        json={"rubroId": rubro["id"]},
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["saldoRubro"]["ejecutadoAdministrativo"] == "100000.00"


@pytest.mark.rf("RF-14")
async def test_rf14_anulacion_con_motivo_libera_saldo(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(cliente_api, headers)
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        valor="1000000.00",
    )
    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "conf-anular"},
        json={"rubroId": rubro["id"]},
    )
    assert confirmacion.status_code == 200

    anulacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/anulacion",
        headers={**headers, "Idempotency-Key": "anular-1"},
        json={"motivo": "Soporte duplicado"},
    )
    assert anulacion.status_code == 200, anulacion.text
    cuerpo = anulacion.json()
    assert cuerpo["estado"] == "Anulado"
    assert cuerpo["motivoAnulacion"] == "Soporte duplicado"
    assert cuerpo["saldoRubro"]["saldoDisponible"] == "10000000.00"
    assert cuerpo["saldoRubro"]["version"] == 2
    assert cuerpo["registroAuditoriaId"]

    saldo = await cliente_api.get(
        f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
        headers=headers,
    )
    assert saldo.json()["ejecutado"] == "0.00"


@pytest.mark.rf("RF-14")
async def test_rf14_segunda_anulacion_devuelve_409(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(cliente_api, headers)
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )
    await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "conf-anular-2"},
        json={"rubroId": rubro["id"]},
    )
    primera = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/anulacion",
        headers={**headers, "Idempotency-Key": "anular-2"},
        json={"motivo": "Soporte duplicado"},
    )
    assert primera.status_code == 200

    segunda = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/anulacion",
        headers={**headers, "Idempotency-Key": "anular-3"},
        json={"motivo": "Otra razón"},
    )
    assert segunda.status_code == 409
    assert segunda.json()["codigo"] == "GASTO_CONFIRMADO_INMUTABLE"


@pytest.mark.rf("RF-14")
async def test_rf14_no_se_anula_un_gasto_propuesto(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro = await _convenio_y_rubro(cliente_api, headers)
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
    )

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/anulacion",
        headers={**headers, "Idempotency-Key": "anular-propuesto"},
        json={"motivo": "No aplica"},
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "SOLICITUD_INVALIDA"
