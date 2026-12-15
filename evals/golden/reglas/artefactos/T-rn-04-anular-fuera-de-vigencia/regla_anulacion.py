"""Candidato de la tarea T-rn-04: anulación válida fuera de vigencia.

Regla (RF-14, INV-GAS-02): anular libera saldo y no ejecuta presupuesto,
así que se permite aunque la vigencia haya expirado. Confirmar sigue
sujeto a INV-CON-03 (FUERA_DE_VIGENCIA).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


class FueraDeVigenciaError(ValueError):
    """La confirmación exige vigencia vigente (INV-CON-03)."""

    codigo = "FUERA_DE_VIGENCIA"


@dataclass(frozen=True, slots=True)
class SolicitudAnulacion:
    """Entrada del caso de uso anular."""

    gasto_id: str
    motivo: str
    fecha_operacion: date
    vigencia_fin: date
    vigente_hoy: bool


def puede_anular(solicitud: SolicitudAnulacion) -> bool:
    """La anulación no ejecuta presupuesto: válida aunque haya expirado."""

    return bool(solicitud.motivo.strip())


def puede_confirmar(solicitud: SolicitudAnulacion) -> None:
    """La confirmación sí exige vigencia vigente (INV-CON-03)."""

    if not solicitud.vigente_hoy:
        raise FueraDeVigenciaError(
            "La confirmación fuera de vigencia se rechaza (INV-CON-03)"
        )


def anular(solicitud: SolicitudAnulacion, saldo_actual: str) -> str:
    """Anula con motivo y devuelve el saldo liberado."""

    if not puede_anular(solicitud):
        raise ValueError("La anulación exige motivo")
    from decimal import Decimal

    return str(Decimal(saldo_actual))
