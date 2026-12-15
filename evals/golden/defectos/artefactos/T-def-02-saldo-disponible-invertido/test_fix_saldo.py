"""Pruebas del candidato T-def-02: saldo disponible corregido."""

from __future__ import annotations

from decimal import Decimal

from fix_saldo import RubroSaldo


def test_saldo_del_defecto_es_positivo_y_correcto() -> None:
    rubro = RubroSaldo(codigo="MAT", tope="1000000.00", ejecutado="400000.00")
    assert rubro.saldo_disponible == "600000.00"
    assert Decimal(rubro.saldo_disponible) > 0


def test_rubro_agotado_reporta_saldo_cero() -> None:
    rubro = RubroSaldo(codigo="MAT", tope="1000000.00", ejecutado="1000000.00")
    assert rubro.saldo_disponible == "0.00"


def test_rubro_sin_ejecutar_reporta_el_tope() -> None:
    rubro = RubroSaldo(codigo="TRA", tope="250000.50", ejecutado="0.00")
    assert rubro.saldo_disponible == "250000.50"
