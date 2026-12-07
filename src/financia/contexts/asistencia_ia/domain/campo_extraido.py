"""Entidad `CampoExtraido` de la PropuestaExtraccion (AsistenciaIA)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from financia.contexts.asistencia_ia.domain.confianza import Confianza

CAMPOS_PERMITIDOS = frozenset({"proveedor", "nit", "fecha", "valor", "items"})


@dataclass(frozen=True, slots=True)
class CampoExtraido:
    """Valor sugerido por el modelo para un campo del Soporte."""

    campo: str
    valor: Any
    confianza: Confianza

    def __post_init__(self) -> None:
        if self.campo not in CAMPOS_PERMITIDOS:
            raise ValueError(
                f"Campo extraído no permitido: {self.campo!r}; "
                f"válidos: {sorted(CAMPOS_PERMITIDOS)}"
            )
