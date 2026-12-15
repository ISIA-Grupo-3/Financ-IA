"""Corrección del candidato T-def-02: saldo disponible correcto.

Defecto: se devolvía `ejecutado - tope`. Corregido: `tope - ejecutado`.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class RubroSaldo:
    """Vista del Rubro con tope y ejecutado como texto de dos decimales."""

    codigo: str
    tope: str
    ejecutado: str

    @property
    def saldo_disponible(self) -> str:
        """CORREGIDO: tope - ejecutado (glosario: Saldo disponible)."""

        return str(
            (Decimal(self.tope) - Decimal(self.ejecutado)).quantize(
                Decimal("0.01")
            )
        )
