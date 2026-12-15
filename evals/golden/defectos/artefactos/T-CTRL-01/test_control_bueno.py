"""Pruebas del control T-CTRL-01: corrección de calidad (esperado Pass)."""

from __future__ import annotations

import pytest
from control_bueno import SumaTopesInvalidaError, validar_suma_topes


def test_suma_exacta_al_monto_se_acepta() -> None:
    validar_suma_topes(["60000000.00", "40000000.00"], "100000000.00")


def test_suma_un_centavo_mas_se_rechaza() -> None:
    with pytest.raises(SumaTopesInvalidaError, match="supera"):
        validar_suma_topes(["60000000.00", "40000000.01"], "100000000.00")


def test_suma_menor_al_monto_se_acepta() -> None:
    validar_suma_topes(["1000000.00"], "100000000.00")
