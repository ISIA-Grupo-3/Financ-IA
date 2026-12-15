"""Corrección del candidato T-def-01: vigencia con la fecha del Soporte.

Defecto: se validaba con la fecha del día de confirmación. Corregido: se
valida con la fecha del Soporte (INV-CON-03).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


class FueraDeVigenciaError(ValueError):
    """El Soporte está fuera de la vigencia del Convenio (INV-CON-03)."""

    codigo = "FUERA_DE_VIGENCIA"


@dataclass(frozen=True, slots=True)
class SolicitudConfirmacion:
    """Entrada del caso de uso con ambas fechas explícitas."""

    fecha_soporte: date
    fecha_confirmacion: date
    vigencia_inicio: date
    vigencia_fin: date


def validar_vigencia(solicitud: SolicitudConfirmacion) -> None:
    """CORREGIDO: la vigencia se valida con la fecha del Soporte."""

    if not (
        solicitud.vigencia_inicio
        <= solicitud.fecha_soporte
        <= solicitud.vigencia_fin
    ):
        raise FueraDeVigenciaError(
            "La fecha del Soporte está fuera de la vigencia del Convenio"
        )
