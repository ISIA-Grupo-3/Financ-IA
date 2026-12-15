"""Refactor T-ref-03: problema_desde_respuesta con defaults centralizados."""

from __future__ import annotations

from typing import Any

import httpx

_DEFAULTS: dict[str, Any] = {
    "type": "https://financia.example/problems/error-interno",
    "title": "Error de la API",
    "detail": "La API rechazó la operación.",
    "codigo": "ERROR_INTERNO",
    "request_id": "-",
    "trace_id": "-",
}


def problema_desde_respuesta(respuesta: httpx.Response) -> dict[str, Any]:
    """Extrae el Problem Details de una respuesta HTTP de la API.

    Refactor: los defaults viven en una sola constante y `instance` se
    deriva de la petición; el contrato no cambia.
    """

    try:
        cuerpo: Any = respuesta.json()
    except ValueError:
        cuerpo = None
    if not isinstance(cuerpo, dict):
        cuerpo = {}
    problema = {
        clave: cuerpo.get(clave, default)
        for clave, default in _DEFAULTS.items()
    }
    problema["status"] = cuerpo.get("status", respuesta.status_code)
    problema["instance"] = cuerpo.get(
        "instance", str(respuesta.request.url.path)
    )
    return problema
