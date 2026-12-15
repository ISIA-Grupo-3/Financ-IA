"""Pruebas del candidato T-rn-06: informe sin gastos confirmados."""

from __future__ import annotations

from datetime import date

import pytest
from regla_informe_vacio import (
    InformeInmutableError,
    LineaInforme,
    generar_informe,
)


def test_informe_sin_gastos_total_cero_con_linea_informativa() -> None:
    informe = generar_informe(
        convenio_id="c-1", fecha_corte=date(2026, 12, 31), gastos_confirmados=[]
    )
    assert informe.total == "0.00"
    assert len(informe.lineas) == 1
    assert "sin gastos confirmados" in informe.lineas[0].descripcion


def test_informe_con_gastos_suma_sus_lineas() -> None:
    informe = generar_informe(
        convenio_id="c-1",
        fecha_corte=date(2026, 12, 31),
        gastos_confirmados=[
            {"descripcion": "Papelería", "valor": "10000.00"},
            {"descripcion": "Transporte", "valor": "5000.00"},
        ],
    )
    assert informe.total == "15000.00"
    assert len(informe.lineas) == 2


def test_informe_emitido_es_inmutable() -> None:
    informe = generar_informe(
        convenio_id="c-1", fecha_corte=date(2026, 12, 31), gastos_confirmados=[]
    )
    with pytest.raises(InformeInmutableError):
        informe.mutar_linea(0, LineaInforme(descripcion="x", valor="1.00"))
