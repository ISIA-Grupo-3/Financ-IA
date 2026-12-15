"""Integración del flujo feliz de creación y confirmación (RF-06)."""

from __future__ import annotations

import pytest

from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    crear_gasto,
)


async def _escenario(cliente_api, headers):
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="10000000.00",
        tope="10000000.00",
    )
    rubro = convenio["rubros"][0]
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro["id"],
        valor="1000000.00",
    )
    return convenio, rubro, gasto


@pytest.mark.rf("RF-06")
async def test_rf06_flujo_feliz_de_confirmacion(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Confirmar gasto aceptando la imputación propuesta"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    convenio, rubro, gasto = await _escenario(cliente_api, headers)

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "conf-1"},
        json={"rubroId": rubro["id"]},
    )
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "Confirmado"
    assert cuerpo["gastoId"] == gasto["id"]
    assert cuerpo["rubroId"] == rubro["id"]
    assert cuerpo["valor"] == "1000000.00"
    assert cuerpo["saldoRubro"]["saldoDisponible"] == "9000000.00"
    assert cuerpo["saldoRubro"]["ejecutado"] == "1000000.00"
    assert cuerpo["saldoRubro"]["version"] == 1
    assert cuerpo["registroAuditoriaId"]

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.status_code == 200
    assert consulta.json()["estado"] == "Confirmado"

    saldo = await cliente_api.get(
        f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
        headers=headers,
    )
    assert saldo.status_code == 200
    assert saldo.json()["saldoDisponible"] == "9000000.00"
    assert saldo.json()["version"] == 1


@pytest.mark.rf("RF-06")
async def test_rf06_confirmacion_admite_correccion_de_valor(
    cliente_api, fabrica_sesiones
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    _, rubro, gasto = await _escenario(cliente_api, headers)

    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "conf-correccion"},
        json={"rubroId": rubro["id"], "valor": "2500000.00"},
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["valor"] == "2500000.00"
    assert respuesta.json()["saldoRubro"]["saldoDisponible"] == "7500000.00"


@pytest.mark.rf("RF-06")
async def test_rf06_confirmacion_corrige_convenio_y_rubro(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Corregir la imputación propuesta y confirmar"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(cliente_api, headers)
    convenio_uno = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="5000000.00",
        tope="5000000.00",
        codigo_rubro="MAT",
    )
    convenio_dos = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="4000000.00",
        tope="4000000.00",
        codigo_rubro="TRA",
    )
    rubro_dos = convenio_dos["rubros"][0]
    gasto = await crear_gasto(
        cliente_api,
        headers,
        convenio_id=convenio_uno["id"],
        valor="1000000.00",
    )

    confirmacion = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "conf-corrige-convenio"},
        json={"convenioId": convenio_dos["id"], "rubroId": rubro_dos["id"]},
    )
    assert confirmacion.status_code == 200, confirmacion.text
    assert confirmacion.json()["convenioId"] == convenio_dos["id"]
    assert confirmacion.json()["rubroId"] == rubro_dos["id"]

    consulta = await cliente_api.get(
        f"/api/v1/gastos/{gasto['id']}", headers=headers
    )
    assert consulta.json()["convenioId"] == convenio_dos["id"]
    assert consulta.json()["rubroId"] == rubro_dos["id"]

    saldo_uno = await cliente_api.get(
        f"/api/v1/convenios/{convenio_uno['id']}/rubros/"
        f"{convenio_uno['rubros'][0]['id']}/saldo",
        headers=headers,
    )
    saldo_dos = await cliente_api.get(
        f"/api/v1/convenios/{convenio_dos['id']}/rubros/{rubro_dos['id']}/saldo",
        headers=headers,
    )
    assert saldo_uno.json()["ejecutado"] == "0.00"
    assert saldo_dos.json()["ejecutado"] == "1000000.00"


@pytest.mark.rf("RF-06")
async def test_rf06_confirmacion_repetida_con_misma_clave_es_idempotente(
    cliente_api,
    fabrica_sesiones,
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    _, rubro, gasto = await _escenario(cliente_api, headers)
    cabeceras_confirmacion = {**headers, "Idempotency-Key": "conf-repetida"}

    primera = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers=cabeceras_confirmacion,
        json={"rubroId": rubro["id"]},
    )
    segunda = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers=cabeceras_confirmacion,
        json={"rubroId": rubro["id"]},
    )
    assert primera.status_code == 200
    assert segunda.status_code == 200
    assert segunda.json() == primera.json()

    tercera = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": "otra-clave"},
        json={"rubroId": rubro["id"]},
    )
    assert tercera.status_code == 409
    assert tercera.json()["codigo"] == "GASTO_CONFIRMADO_INMUTABLE"


@pytest.mark.rf("RF-06")
async def test_rf06_idempotencia_con_cuerpo_distinto_devuelve_409(
    cliente_api,
    fabrica_sesiones,
) -> None:
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    _, rubro, gasto = await _escenario(cliente_api, headers)
    clave = "conf-cuerpo-distinto"

    primera = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": clave},
        json={"rubroId": rubro["id"]},
    )
    assert primera.status_code == 200

    segunda = await cliente_api.post(
        f"/api/v1/gastos/{gasto['id']}/confirmacion",
        headers={**headers, "Idempotency-Key": clave},
        json={"rubroId": rubro["id"], "valor": "10.00"},
    )
    assert segunda.status_code == 409
    assert segunda.json()["codigo"] == "RECURSO_DUPLICADO"
