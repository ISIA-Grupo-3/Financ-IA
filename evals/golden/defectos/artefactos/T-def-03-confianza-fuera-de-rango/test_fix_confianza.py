"""Pruebas del candidato T-def-03: Confianza en rango [0, 1]."""

from __future__ import annotations

import pytest
from fix_confianza import Confianza, ConfianzaInvalidaError


@pytest.mark.parametrize("valor", [1.5, -0.01, 1.0001])
def test_confianza_fuera_de_rango_se_rechaza(valor: float) -> None:
    with pytest.raises(ConfianzaInvalidaError, match="entre 0 y 1"):
        Confianza(valor=valor)


def test_limites_cerrados_cero_y_uno_se_aceptan() -> None:
    assert Confianza(valor=0.0).valor == 0.0
    assert Confianza(valor=1.0).valor == 1.0


def test_confianza_normal_se_conserva() -> None:
    assert Confianza(valor=0.87).valor == 0.87
