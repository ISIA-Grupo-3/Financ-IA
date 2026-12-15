"""Corrección del candidato T-def-04: motivo de anulación obligatorio.

Defecto: se aceptaba un motivo vacío. Corregido: se normaliza y se exige
contenido visible.
"""

from __future__ import annotations

MAXIMO_CARACTERES = 500


class MotivoAnulacionInvalidoError(ValueError):
    """La anulación exige un motivo con contenido visible."""


def validar_motivo_anulacion(motivo: str) -> str:
    """CORREGIDO: normaliza y rechaza motivos sin contenido visible."""

    normalizado = motivo.strip()
    if not normalizado:
        raise MotivoAnulacionInvalidoError(
            "La anulación exige un motivo con contenido visible"
        )
    if len(normalizado) > MAXIMO_CARACTERES:
        raise MotivoAnulacionInvalidoError(
            f"El motivo de anulación admite hasta {MAXIMO_CARACTERES} caracteres"
        )
    return normalizado
