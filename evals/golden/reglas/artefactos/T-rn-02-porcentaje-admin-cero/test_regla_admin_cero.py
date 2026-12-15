"""Pruebas del candidato T-rn-02: 0 % administrativo rechaza todo."""

from __future__ import annotations

from decimal import Decimal

import pytest
from regla_admin_cero import (
    LimiteAdministrativoError,
    limite_administrativo,
    validar_gasto_administrativo,
)


def test_limite_cero_con_porcentaje_cero() -> None:
    assert limite_administrativo("10000000.00", "0.0000") == Decimal("0.00")


@pytest.mark.parametrize("valor", ["0.01", "1000.00"])
def test_todo_gasto_administrativo_se_rechaza_con_cero_pactado(
    valor: str,
) -> None:
    with pytest.raises(LimiteAdministrativoError):
        validar_gasto_administrativo(
            monto="10000000.00",
            porcentaje="0.0000",
            ejecutado="0.00",
            valor=valor,
        )


def test_gasto_dentro_del_diez_por_ciento_por_defecto_se_acepta() -> None:
    validar_gasto_administrativo(
        monto="10000000.00",
        porcentaje="0.1000",
        ejecutado="0.00",
        valor="1000000.00",
    )


def test_gasto_un_centavo_sobre_el_diez_por_ciento_se_rechaza() -> None:
    with pytest.raises(LimiteAdministrativoError):
        validar_gasto_administrativo(
            monto="10000000.00",
            porcentaje="0.1000",
            ejecutado="0.00",
            valor="1000000.01",
        )
