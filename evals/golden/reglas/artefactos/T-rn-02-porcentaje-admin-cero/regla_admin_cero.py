"""Candidato de la tarea T-rn-02: límite administrativo con 0 % pactado.

Regla de negocio (RF-15, INV-CON-04): el límite administrativo es
monto * porcentaje pactado; con 0 % todo gasto administrativo se rechaza.
"""

from __future__ import annotations

from decimal import Decimal

LIMITE_ADMINISTRATIVO = "LIMITE_ADMINISTRATIVO"


class LimiteAdministrativoError(ValueError):
    """El gasto administrativo supera el porcentaje pactado (INV-CON-04)."""

    codigo = LIMITE_ADMINISTRATIVO


def limite_administrativo(monto: str, porcentaje: str) -> Decimal:
    """Monto máximo de gastos administrativos del Convenio."""

    return (Decimal(monto) * Decimal(porcentaje)).quantize(Decimal("0.01"))


def validar_gasto_administrativo(
    *, monto: str, porcentaje: str, ejecutado: str, valor: str
) -> None:
    """Rechaza el gasto si el acumulado administrativo supera el límite."""

    limite = limite_administrativo(monto, porcentaje)
    acumulado = Decimal(ejecutado) + Decimal(valor)
    if acumulado > limite:
        raise LimiteAdministrativoError(
            f"El gasto administrativo supera el límite pactado de {limite} COP"
        )
