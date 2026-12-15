"""Corrección del candidato T-def-03: Confianza con rango [0, 1].

Defecto: se aceptaba cualquier float (llegó una confianza de 1,5 a la UI).
Corregido: rango cerrado [0, 1].
"""

from __future__ import annotations

from dataclasses import dataclass


class ConfianzaInvalidaError(ValueError):
    """La Confianza debe estar en el rango cerrado [0, 1]."""


@dataclass(frozen=True, slots=True)
class Confianza:
    """Confianza por campo de la propuesta de extracción (INV-PRO-01)."""

    valor: float

    def __post_init__(self) -> None:
        if not (0.0 <= self.valor <= 1.0):
            raise ConfianzaInvalidaError(
                f"La Confianza debe estar entre 0 y 1 (recibido: {self.valor})"
            )
