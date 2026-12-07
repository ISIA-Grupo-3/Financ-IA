"""Pruebas del objeto de valor NIT (RF-01, INV-DON-01)."""

from __future__ import annotations

import pytest

from financia.shared.domain.nit import NIT, digito_verificacion


@pytest.mark.rf("RF-01")
def test_rf01_nit_valido_normaliza_y_calcula_dv() -> None:
    nit = NIT.desde("900.123.456-6")

    assert nit.valor == "9001234566"
    assert nit.numero == "900123456"
    assert nit.dv == 6
    assert digito_verificacion("900123456") == 6
    assert str(nit) == "900123456-6"


@pytest.mark.rf("RF-01")
def test_rf01_nit_con_dv_incorrecto_es_invalido() -> None:
    """Escenario: Rechazar NIT con dígito de verificación inválido"""
    with pytest.raises(ValueError, match="Dígito de verificación"):
        NIT.desde("900.123.456-7")


@pytest.mark.rf("RF-01")
def test_rf01_nit_malformado_es_invalido() -> None:
    with pytest.raises(ValueError):
        NIT.desde("90012345")


@pytest.mark.rf("RF-01")
def test_rf01_nit_diez_digitos_sin_dv_tambien_es_invalido() -> None:
    with pytest.raises(ValueError):
        NIT.desde("9001234567")
