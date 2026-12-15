"""Consistencia concurrente de la Confirmación (NFR-11)."""

from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import func, select

from financia.shared.infrastructure.models import OutboxEventoModel
from tests.identidad import sembrar_identidad
from tests.integration.api_helpers import (
    cabeceras,
    crear_convenio,
    crear_donante,
    crear_gasto,
)


@pytest.mark.nfr("NFR-11")
@pytest.mark.rf("RF-06")
@pytest.mark.rf("RF-07")
async def test_nfr11_50_confirmaciones_dejan_exactamente_10_aceptadas(
    cliente_api, fabrica_sesiones
) -> None:
    """Escenario: Confirmaciones concurrentes no sobre-ejecutan un rubro"""
    organizacion_id, usuario_id = await sembrar_identidad(fabrica_sesiones)
    headers = cabeceras(organizacion_id, usuario_id)
    donante = await crear_donante(cliente_api, headers)
    convenio = await crear_convenio(
        cliente_api,
        headers,
        donante_id=donante["id"],
        monto="10000000.00",
        tope="10000000.00",
    )
    rubro = convenio["rubros"][0]

    gastos = []
    for indice in range(50):
        gastos.append(
            await crear_gasto(
                cliente_api,
                headers,
                convenio_id=convenio["id"],
                rubro_id=rubro["id"],
                valor="1000000.00",
                proveedor_nombre=f"Proveedor {indice}",
            )
        )

    async def confirmar(indice: int):
        return await cliente_api.post(
            f"/api/v1/gastos/{gastos[indice]['id']}/confirmacion",
            headers={
                **headers,
                "Idempotency-Key": f"concurrente-{indice}",
            },
            json={"rubroId": rubro["id"]},
        )

    respuestas = await asyncio.gather(
        *(confirmar(indice) for indice in range(50))
    )

    aceptadas = [r for r in respuestas if r.status_code == 200]
    rechazadas = [r for r in respuestas if r.status_code != 200]
    assert len(aceptadas) == 10, [r.status_code for r in respuestas]
    assert len(rechazadas) == 40
    assert all(r.status_code == 409 for r in rechazadas)
    assert all(r.json()["codigo"] == "SOBRE_EJECUCION" for r in rechazadas)
    assert all(r.status_code < 500 for r in respuestas)

    saldo = await cliente_api.get(
        f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
        headers=headers,
    )
    assert saldo.status_code == 200, saldo.text
    assert saldo.json()["ejecutado"] == "10000000.00"
    assert saldo.json()["saldoDisponible"] == "0.00"
    assert saldo.json()["version"] == 10

    async with fabrica_sesiones() as session:
        eventos = await session.scalar(
            select(func.count())
            .select_from(OutboxEventoModel)
            .where(
                OutboxEventoModel.organizacion_id == organizacion_id,
                OutboxEventoModel.event_type == "GastoConfirmado",
            )
        )
        assert eventos == 10
