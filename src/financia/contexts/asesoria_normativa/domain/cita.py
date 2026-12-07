"""Objeto de valor `Cita` (AsesoriaNormativa).

Regla de `docs/specs/sdd/domain-model.yaml`: documento, versión, artículo o
sección, fragmento y puntaje. INV-NOR-01 exige puntaje > 0,75.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID

from financia.contexts.asesoria_normativa.domain.relevancia import (
    validar_puntaje_cita,
)
from financia.shared.domain.ids import nuevo_id


@dataclass(frozen=True, slots=True)
class Cita:
    """Referencia verificable a un Fragmento del corpus."""

    documento_fuente_id: UUID
    fragmento_id: UUID
    version_documento: int
    fragmento_texto: str
    puntaje: Decimal
    articulo: str | None = None
    seccion: str | None = None
    id: UUID = field(default_factory=nuevo_id)
    titulo_documento: str = ""

    def __post_init__(self) -> None:
        if self.version_documento < 1:
            raise ValueError("La versión del documento citado debe ser ≥ 1")
        if not self.fragmento_texto.strip():
            raise ValueError("La Cita debe conservar el texto del Fragmento")
        object.__setattr__(self, "puntaje", validar_puntaje_cita(self.puntaje))
