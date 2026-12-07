"""Objeto de valor `Imputacion` (EjecucionGastos).

Regla de `docs/specs/sdd/domain-model.yaml`: convenioId + código de rubro.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Imputacion:
    """Asignación de un Gasto a un Convenio y un Rubro."""

    convenio_id: UUID
    rubro_codigo: str

    def __post_init__(self) -> None:
        if not self.rubro_codigo.strip():
            raise ValueError("La Imputación exige el código del Rubro")

    def __str__(self) -> str:
        return f"Imputacion({self.convenio_id}, {self.rubro_codigo})"
