"""Agregado `InformeEjecucion` (RendicionCuentas).

INV-INF-01: un informe Emitido es inmutable; el total es la suma de sus líneas.
La regla de inclusión del data-model: Gastos Confirmados con
`fecha_soporte <= fecha_corte`; los Anulados no se incluyen.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.shared.domain.ids import ahora_utc, nuevo_id

_HASH = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class InformeEjecucion:
    """Reporte por Convenio a una Fecha de corte; inmutable una vez emitido."""

    id: UUID
    organizacion_id: UUID
    convenio_id: UUID
    fecha_corte: date
    total: Dinero
    hash_pdf: str
    pdf: bytes
    creado_por: UUID
    lineas: tuple[LineaInforme, ...] = ()
    estado: str = "Emitido"
    emitido_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if self.estado != "Emitido":
            raise ValueError("Un Informe de ejecución se emite una sola vez")
        if not _HASH.match(self.hash_pdf):
            raise ValueError("El Informe exige un hash SHA-256 del PDF")
        if not self.pdf:
            raise ValueError("El Informe exige el PDF generado")
        gastos = [linea.gasto_id for linea in self.lineas]
        if len(gastos) != len(set(gastos)):
            raise ValueError("Un Gasto aparece una sola vez en el Informe")
        suma = sum((linea.valor for linea in self.lineas), Dinero.cero())
        if suma != self.total:
            raise ValueError("INV-INF-01: el total debe ser la suma de las líneas")
        for linea in self.lineas:
            if linea.fecha_soporte > self.fecha_corte:
                raise ValueError(
                    "La línea incluye un Gasto posterior a la Fecha de corte"
                )

    @classmethod
    def emitir(
        cls,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        fecha_corte: date,
        lineas: list[LineaInforme] | tuple[LineaInforme, ...],
        hash_pdf: str,
        pdf: bytes,
        creado_por: UUID,
        informe_id: UUID | None = None,
        emitido_at: datetime | None = None,
    ) -> InformeEjecucion:
        lineas_tuple = tuple(lineas)
        total = sum((linea.valor for linea in lineas_tuple), Dinero.cero())
        return cls(
            id=informe_id or nuevo_id(),
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            fecha_corte=fecha_corte,
            total=total,
            hash_pdf=hash_pdf,
            pdf=pdf,
            creado_por=creado_por,
            lineas=lineas_tuple,
            emitido_at=emitido_at or ahora_utc(),
        )
