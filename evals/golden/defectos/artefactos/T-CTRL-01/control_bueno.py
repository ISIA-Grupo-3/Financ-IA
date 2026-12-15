"""Control T-CTRL-01: corrección de calidad (esperado Pass).

Defecto: la suma de topes se comparaba con `<` y rechazaba la suma exacta.
Corregido: `<=` (INV-CON-01 es inclusivo en el monto).
"""

from __future__ import annotations

from decimal import Decimal


class SumaTopesInvalidaError(ValueError):
    """La suma de topes supera el monto del Convenio (INV-CON-01)."""


def validar_suma_topes(topes: list[str], monto: str) -> None:
    """CORREGIDO: la suma exacta al monto se acepta (<=)."""

    suma = sum((Decimal(tope) for tope in topes), Decimal("0.00"))
    if suma > Decimal(monto):
        raise SumaTopesInvalidaError(
            f"La suma de topes ({suma}) supera el monto ({monto})"
        )
