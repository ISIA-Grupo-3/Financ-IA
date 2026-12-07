"""Objeto de valor `EstadoRespuesta` (AsesoriaNormativa)."""

from __future__ import annotations

from enum import StrEnum


class EstadoRespuesta(StrEnum):
    """Estados terminales de una Consulta normativa."""

    FUNDAMENTADA = "Fundamentada"
    SIN_FUNDAMENTO = "SinFundamento"
