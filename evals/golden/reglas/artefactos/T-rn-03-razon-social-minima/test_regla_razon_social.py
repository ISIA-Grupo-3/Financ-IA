"""Pruebas del candidato T-rn-03: razón social mínima de 3 caracteres."""

from __future__ import annotations

import pytest
from regla_razon_social import RazonSocialInvalidaError, validar_razon_social


@pytest.mark.parametrize("razon", ["A", "AB", "  A  "])
def test_razon_social_corta_se_rechaza(razon: str) -> None:
    with pytest.raises(RazonSocialInvalidaError, match="al menos 3"):
        validar_razon_social(razon)


def test_razon_social_de_tres_caracteres_se_acepta() -> None:
    assert validar_razon_social("ABC") == "ABC"


def test_razon_social_con_espacios_se_normaliza() -> None:
    assert validar_razon_social("  Fundación Ejemplo  ") == "Fundación Ejemplo"
