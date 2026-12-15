"""Refactor T-ref-02: cabeceras_entrada aplanada, mismo contrato."""

from __future__ import annotations

from typing import Any


def cabeceras_entrada(ctx: Any) -> dict[str, str]:
    """Cabeceras HTTP de la petición MCP; vacío en stdio o sin contexto.

    Refactor: las cuatro guardias se aplanan; el contrato no cambia.
    """

    if ctx is None:
        return {}
    try:
        peticion = ctx.request_context.request
    except (ValueError, AttributeError):
        return {}
    cabeceras = getattr(peticion, "headers", None) if peticion else None
    if not cabeceras:
        return {}
    return {str(clave).lower(): valor for clave, valor in cabeceras.items()}
