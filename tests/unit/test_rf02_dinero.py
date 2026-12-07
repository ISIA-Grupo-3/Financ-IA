"""Pruebas del objeto de valor Dinero (RF-02, RF-06)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from financia.shared.domain.dinero import Dinero


@pytest.mark.rf("RF-02")
@pytest.mark.rf("RF-06")
def test_rf02_dinero_negativo_es_rechazado() -> None:
    with pytest.raises(ValueError, match="negativo"):
        Dinero(Decimal("-0.01"))


@pytest.mark.rf("RF-02")
def test_rf02_dinero_normaliza_a_dos_decimales() -> None:
    assert Dinero("1234.5").monto == Decimal("1234.50")
    assert str(Dinero("1234.5")) == "1234.50"
    assert Dinero.MONEDA == "COP"


@pytest.mark.rf("RF-02")
def test_rf02_dinero_rechaza_mas_de_dos_decimales() -> None:
    with pytest.raises(ValueError, match="dos decimales"):
        Dinero("1.234")


@pytest.mark.rf("RF-06")
def test_rf06_dinero_no_permite_saldo_negativo_al_restar() -> None:
    with pytest.raises(ValueError, match="negativo"):
        Dinero("100.00").restar(Dinero("100.01"))
