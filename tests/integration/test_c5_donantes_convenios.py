"""Integración de Donantes, Convenios y saldos por Rubro (RF-01, RF-02)."""

from __future__ import annotations

import pytest

from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    nit_valido,
)


@pytest.mark.rf("RF-01")
@pytest.mark.rf("RF-02")
async def test_rf01_rf02_alta_y_consulta_de_donante_y_convenio(
    cliente_api,
    fabrica_sesiones,
) -> None:
    """Escenario: Registrar donante con NIT válido

    Escenario: Registrar convenio con rubros dentro del monto
    """
    organizacion_id, usuario_id = await sembrar_identidad(fabrica_sesiones)
    headers = cabeceras(organizacion_id, usuario_id)

    donante = await crear_donante(
        cliente_api, headers, nit=nit_valido("900123456")
    )
    assert donante["nit"] == nit_valido("900123456")
    assert donante["organizacionId"] == str(organizacion_id)

    consulta = await cliente_api.get(
        f"/api/v1/donantes/{donante['id']}", headers=headers
    )
    assert consulta.status_code == 200
    assert consulta.json()["razonSocial"] == "Donante de prueba"

    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="6000000.00",
        tope="6000000.00",
    )
    assert convenio["monto"] == "6000000.00"
    assert convenio["version"] == 0
    assert len(convenio["rubros"]) == 1
    rubro = convenio["rubros"][0]
    assert rubro["tope"] == "6000000.00"
    assert rubro["ejecutado"] == "0.00"
    assert rubro["saldoDisponible"] == "6000000.00"

    saldo = await cliente_api.get(
        f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
        headers=headers,
    )
    assert saldo.status_code == 200, saldo.text
    cuerpo = saldo.json()
    assert cuerpo["saldoDisponible"] == "6000000.00"
    assert cuerpo["limiteAdministrativo"] == "600000.00"


@pytest.mark.rf("RF-01")
async def test_rf01_nit_duplicado_en_la_organizacion(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Rechazar NIT duplicado dentro de la misma organización"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    nit = nit_valido("900123456")
    await crear_donante(cliente_api, headers, nit=nit)

    respuesta = await cliente_api.post(
        "/api/v1/donantes",
        headers=headers,
        json={
            "nit": nit,
            "razonSocial": "Otro donante",
            "tipoDonante": "Empresa",
        },
    )
    assert respuesta.status_code == 409
    assert respuesta.headers["content-type"].startswith(
        "application/problem+json"
    )
    assert respuesta.json()["codigo"] == "RECURSO_DUPLICADO"


@pytest.mark.rf("RF-02")
async def test_rf02_suma_de_topes_supera_monto(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Rechazar convenio cuya suma de topes supera el monto"""
    headers = cabeceras(*await sembrar_identidad(fabrica_sesiones))
    donante = await crear_donante(cliente_api, headers)

    respuesta = await cliente_api.post(
        "/api/v1/convenios",
        headers=headers,
        json={
            "donanteId": donante["id"],
            "nombre": "Convenio inválido",
            "monto": "1000000.00",
            "vigenciaInicio": "2026-01-01",
            "vigenciaFin": "2026-12-31",
            "rubros": [
                {"codigo": "MAT", "nombre": "Materiales", "tope": "1000001.00"}
            ],
        },
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "SOLICITUD_INVALIDA"
