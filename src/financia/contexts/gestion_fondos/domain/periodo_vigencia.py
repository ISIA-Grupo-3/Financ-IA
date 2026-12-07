"""Objeto de valor `PeriodoVigencia` del agregado Convenio.

Regla de `docs/specs/sdd/domain-model.yaml`: inicio ≤ fin. La comparación con
la fecha del Soporte es inclusiva en ambos extremos (INV-CON-03).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class PeriodoVigencia:
    """Intervalo cerrado de vigencia de un Convenio."""

    inicio: date
    fin: date

    def __post_init__(self) -> None:
        if not isinstance(self.inicio, date) or not isinstance(self.fin, date):
            raise ValueError("La vigencia exige fechas de negocio")
        if self.inicio > self.fin:
            raise ValueError("La vigencia no puede iniciar después de terminar")

    def contiene(self, fecha: date) -> bool:
        """INV-CON-03: la fecha del Soporte debe estar dentro de la vigencia."""

        return self.inicio <= fecha <= self.fin

    def se_solapa_con(self, otro: PeriodoVigencia) -> bool:
        return self.inicio <= otro.fin and otro.inicio <= self.fin
