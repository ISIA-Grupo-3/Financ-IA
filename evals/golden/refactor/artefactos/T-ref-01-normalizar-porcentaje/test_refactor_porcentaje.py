"""Pruebas del refactor T-ref-01: comportamiento normalizado intacto."""

from __future__ import annotations

from decimal import Decimal

import pytest
from refactor_porcentaje import PorcentajeInvalidoError, normalizar_porcentaje


def test_comportamiento_intacto_cuatro_decimales() -> None:
    assert normalizar_porcentaje("0.1234") == Decimal("0.1234")
    assert normalizar_porcentaje(1) == Decimal("1.0000")
    assert normalizar_porcentaje(0) == Decimal("0.0000")


@pytest.mark.parametrize("valor", ["1.0001", "-0.01"])
def test_fuera_de_rango_error_de_dominio(valor: str) -> None:
    with pytest.raises(PorcentajeInvalidoError, match="entre 0 y 1"):
        normalizar_porcentaje(valor)


def test_no_numerico_error_de_dominio() -> None:
    with pytest.raises(PorcentajeInvalidoError, match="no es numérico"):
        normalizar_porcentaje("abc")


def test_cinco_decimales_error_de_dominio() -> None:
    with pytest.raises(PorcentajeInvalidoError, match="cuatro decimales"):
        normalizar_porcentaje("0.12345")
