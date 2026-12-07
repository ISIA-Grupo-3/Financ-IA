"""Regla de relevancia del RAG normativo.

INV-NOR-01: si ningún fragmento **supera** el umbral de relevancia de 0,75, la
respuesta es `SinFundamento`. El borde exacto 0,75 no fundamenta: la comparación
es estricta.
"""

from __future__ import annotations

from decimal import Decimal

UMBRAL_RELEVANCIA = Decimal("0.750")


def supera_umbral(puntaje: Decimal | float | str | None) -> bool:
    if puntaje is None:
        return False
    return Decimal(str(puntaje)) > UMBRAL_RELEVANCIA


def validar_puntaje_cita(puntaje: Decimal | float | str) -> Decimal:
    valor = Decimal(str(puntaje))
    if not supera_umbral(valor):
        raise ValueError(
            "Una Cita exige un puntaje estrictamente mayor que 0,75 "
            "(INV-NOR-01)"
        )
    if valor > 1:
        raise ValueError("El puntaje de una Cita no puede superar 1")
    return valor
