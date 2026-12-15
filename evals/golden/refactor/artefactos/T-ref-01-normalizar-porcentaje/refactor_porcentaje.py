"""Refactor T-ref-01: normalización del porcentaje como función pura.

El original usaba un `except Exception` amplio y anidaba la validación.
Refactor: errores de dominio explícitos, sin comportamiento cambiado.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

_CUATRO_DECIMALES = Decimal("0.0001")


class PorcentajeInvalidoError(ValueError):
    """El porcentaje administrativo no es válido."""


def normalizar_porcentaje(valor: Decimal | int | str) -> Decimal:
    """Normaliza a cuatro decimales con validación explícita de dominio."""

    try:
        porcentaje = Decimal(str(valor))
    except InvalidOperation as exc:
        raise PorcentajeInvalidoError(
            "Porcentaje administrativo inválido: no es numérico"
        ) from exc
    if not (0 <= porcentaje <= 1):
        raise PorcentajeInvalidoError(
            "El porcentaje administrativo debe estar entre 0 y 1"
        )
    if porcentaje.as_tuple().exponent < -4:
        raise PorcentajeInvalidoError(
            "El porcentaje administrativo admite hasta cuatro decimales"
        )
    return porcentaje.quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)
