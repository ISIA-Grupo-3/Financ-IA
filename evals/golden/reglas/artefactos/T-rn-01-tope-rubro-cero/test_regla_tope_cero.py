"""Pruebas del candidato T-rn-01: tope de Rubro no puede ser COP 0,00."""

from __future__ import annotations

from decimal import Decimal

import pytest
from regla_tope_cero import TopeInvalidoError, validar_tope_rubro


@pytest.mark.parametrize(
    "tope",
    ["0.00", "-1.00"],
)
def test_tope_cero_o_negativo_se_rechaza(tope: str) -> None:
    with pytest.raises(TopeInvalidoError, match="mayor que COP 0,00"):
        validar_tope_rubro(tope)


def test_tope_de_un_centavo_se_acepta() -> None:
    validar_tope_rubro("0.01")
    assert Decimal("0.01") > 0


def test_tope_normal_se_acepta() -> None:
    validar_tope_rubro("6000000.00")
