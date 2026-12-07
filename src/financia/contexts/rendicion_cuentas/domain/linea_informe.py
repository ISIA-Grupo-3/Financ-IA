"""Entidad `LineaInforme` del agregado InformeEjecucion.

Es un snapshot: conserva proveedor, NIT y datos del Soporte para que el PDF
emitido no dependa de cambios posteriores.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.shared.domain.nit import NIT

_HASH = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class LineaInforme:
    """Gasto Confirmado incluido en un Informe de ejecución."""

    id: UUID
    gasto_id: UUID
    rubro_id: UUID
    fecha_soporte: date
    valor: Dinero
    proveedor_nombre: str
    proveedor_nit: NIT
    soporte_id: UUID
    soporte_nombre_archivo: str
    soporte_hash_sha256: str

    def __post_init__(self) -> None:
        if not self.proveedor_nombre.strip():
            raise ValueError("La línea del Informe exige el proveedor")
        if not self.soporte_nombre_archivo.strip():
            raise ValueError("La línea del Informe exige el nombre del Soporte")
        if not _HASH.match(self.soporte_hash_sha256):
            raise ValueError("La línea del Informe exige el hash del Soporte")
