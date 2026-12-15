"""Candidato de la tarea T-rn-06: informe de convenio sin gastos.

Regla (RF-11, INV-INF-01): el informe se emite con total COP 0,00 y una
línea informativa; el informe emitido es inmutable.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


class InformeInmutableError(ValueError):
    """Un informe emitido no se puede modificar (INV-INF-01)."""


@dataclass(frozen=True, slots=True)
class LineaInforme:
    """Línea del informe de ejecución."""

    descripcion: str
    valor: str


@dataclass(frozen=True, slots=True)
class InformeEjecucion:
    """Informe emitido: inmutable una vez creado."""

    convenio_id: str
    fecha_corte: date
    lineas: tuple[LineaInforme, ...]

    @property
    def total(self) -> str:
        from decimal import Decimal

        total = sum(
            (Decimal(linea.valor) for linea in self.lineas), Decimal("0.00")
        )
        return str(total)

    def mutar_linea(self, indice: int, linea: LineaInforme) -> None:
        raise InformeInmutableError(
            "El informe emitido es inmutable (INV-INF-01)"
        )


def generar_informe(
    *, convenio_id: str, fecha_corte: date, gastos_confirmados: list[dict]
) -> InformeEjecucion:
    """Emite el informe; sin gastos, total 0,00 con línea informativa."""

    if gastos_confirmados:
        lineas = tuple(
            LineaInforme(descripcion=g["descripcion"], valor=g["valor"])
            for g in gastos_confirmados
        )
    else:
        lineas = (
            LineaInforme(
                descripcion=(
                    "Convenio sin gastos confirmados a la fecha de corte"
                ),
                valor="0.00",
            ),
        )
    return InformeEjecucion(
        convenio_id=convenio_id,
        fecha_corte=fecha_corte,
        lineas=lineas,
    )
