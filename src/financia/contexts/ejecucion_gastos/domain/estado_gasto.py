"""Objeto de valor `EstadoGasto` (EjecucionGastos)."""

from __future__ import annotations

from enum import StrEnum


class EstadoGasto(StrEnum):
    """Transiciones: Propuesto → Confirmado → Anulado (terminal)."""

    PROPUESTO = "Propuesto"
    CONFIRMADO = "Confirmado"
    ANULADO = "Anulado"
