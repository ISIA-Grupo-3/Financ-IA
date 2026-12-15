"""Candidato de la tarea T-rn-05: umbral de relevancia estricto (INV-NOR-01)."""

from __future__ import annotations

from dataclasses import dataclass

UMBRAL_RELEVANCIA = 0.75


@dataclass(frozen=True, slots=True)
class FragmentoPuntuado:
    """Fragmento del corpus con su puntaje de relevancia."""

    id: str
    puntaje: float


def fundamenta(fragmento: FragmentoPuntuado) -> bool:
    """Un Fragmento fundamenta solo si supera ESTRICTAMENTE 0,75."""

    return fragmento.puntaje > UMBRAL_RELEVANCIA


def responder(fragmentos: list[FragmentoPuntuado]) -> str:
    """Fundamentada si algún Fragmento fundamenta; SinFundamento en otro caso."""

    return (
        "Fundamentada"
        if any(fundamenta(fragmento) for fragmento in fragmentos)
        else "SinFundamento"
    )
