"""Candidato de la tarea T-rn-03: razón social del Donante >= 3 caracteres."""

from __future__ import annotations

MINIMO_CARACTERES = 3


class RazonSocialInvalidaError(ValueError):
    """La razón social del Donante es demasiado corta."""


def validar_razon_social(razon_social: str) -> str:
    """Normaliza y exige al menos 3 caracteres visibles."""

    normalizada = razon_social.strip()
    if len(normalizada) < MINIMO_CARACTERES:
        raise RazonSocialInvalidaError(
            "La razón social del Donante debe tener al menos "
            f"{MINIMO_CARACTERES} caracteres"
        )
    return normalizada
