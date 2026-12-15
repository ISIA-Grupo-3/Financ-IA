"""Objeto de valor `Confianza` (AsistenciaIA).

Regla de `docs/specs/sdd/domain-model.yaml`: valor entre 0 y 1 por campo
extraído. La precisión física es `numeric(4,3)`.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

_TRES_DECIMALES = Decimal("0.001")


@dataclass(frozen=True, slots=True)
class Confianza:
    """Nivel de confianza de un campo extraído, entre 0 y 1."""

    valor: Decimal

    def __post_init__(self) -> None:
        try:
            numero = Decimal(str(self.valor))
        except Exception as exc:  # noqa: BLE001 - error de validación propio
            raise ValueError("La Confianza debe ser un decimal") from exc
        if numero < 0 or numero > 1:
            raise ValueError("La Confianza debe estar entre 0 y 1")
        exponente = numero.as_tuple().exponent
        if not isinstance(exponente, int) or exponente < -3:
            raise ValueError("La Confianza admite como máximo tres decimales")
        object.__setattr__(
            self,
            "valor",
            numero.quantize(_TRES_DECIMALES, rounding=ROUND_HALF_UP),
        )

    @classmethod
    def desde(cls, valor: Decimal | float | str) -> Confianza:
        return cls(Decimal(str(valor)))

    def como_decimal(self) -> Decimal:
        return self.valor
