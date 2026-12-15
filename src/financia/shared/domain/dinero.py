"""Objeto de valor `Dinero` del shared kernel.

Reglas de `docs/specs/sdd/domain-model.yaml`:

- Decimal de 2 posiciones.
- Moneda COP.
- No negativo.

El objeto es inmutable y normaliza el valor a dos decimales. Se comparte entre
contextos porque el dominio lo declara en varios agregados (Convenio, Gasto e
InformeEjecucion) y E2-03 prohíbe que un contexto importe el `domain` de otro.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

_MONEDA = "COP"
_DOS_DECIMALES = Decimal("0.01")
_MAXIMO = Decimal("999999999999.99")


def _a_decimal(valor: Decimal | int | str | float) -> Decimal:
    if isinstance(valor, bool):
        raise ValueError("Dinero no acepta booleanos")
    try:
        return Decimal(str(valor))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Valor monetario inválido: {valor!r}") from exc


@dataclass(frozen=True, slots=True)
class Dinero:
    """Importe en pesos colombianos con dos decimales y sin signo."""

    monto: Decimal

    MONEDA = _MONEDA

    def __post_init__(self) -> None:
        valor = _a_decimal(self.monto)
        if not valor.is_finite():
            raise ValueError("Dinero debe ser un valor finito")
        if valor < 0:
            raise ValueError("Dinero no puede ser negativo")
        exponente = valor.as_tuple().exponent
        if not isinstance(exponente, int) or exponente < -2:
            raise ValueError("Dinero admite como máximo dos decimales")
        normalizado = valor.quantize(_DOS_DECIMALES, rounding=ROUND_HALF_UP)
        if normalizado > _MAXIMO:
            raise ValueError("Dinero excede la precisión numeric(14,2)")
        object.__setattr__(self, "monto", normalizado)

    @classmethod
    def cero(cls) -> Dinero:
        return cls(Decimal("0.00"))

    @classmethod
    def desde(cls, valor: Decimal | int | str | float) -> Dinero:
        return cls(_a_decimal(valor))

    def sumar(self, otro: Dinero) -> Dinero:
        return Dinero(self.monto + otro.monto)

    def restar(self, otro: Dinero) -> Dinero:
        return Dinero(self.monto - otro.monto)

    def multiplicar_por(self, factor: Decimal | int | str) -> Dinero:
        factor_decimal = _a_decimal(factor)
        return Dinero(
            (self.monto * factor_decimal).quantize(
                _DOS_DECIMALES, rounding=ROUND_HALF_UP
            )
        )

    def __add__(self, otro: Dinero) -> Dinero:
        return self.sumar(otro)

    def __sub__(self, otro: Dinero) -> Dinero:
        return self.restar(otro)

    def __lt__(self, otro: Dinero) -> bool:
        return self.monto < otro.monto

    def __le__(self, otro: Dinero) -> bool:
        return self.monto <= otro.monto

    def __gt__(self, otro: Dinero) -> bool:
        return self.monto > otro.monto

    def __ge__(self, otro: Dinero) -> bool:
        return self.monto >= otro.monto

    def __str__(self) -> str:
        return f"{self.monto:.2f}"

    def como_decimal(self) -> Decimal:
        return self.monto
