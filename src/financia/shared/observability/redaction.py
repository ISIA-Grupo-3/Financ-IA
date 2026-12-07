"""Redacción de datos personales y contenido sensible en eventos de log."""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

# Claves que nunca deben aparecer con valor en un log. Se comparan en
# minúsculas y con el nombre exacto de la clave del evento.
CLAVES_SENSIBLES = frozenset(
    {
        "authorization",
        "cookie",
        "set-cookie",
        "password",
        "passwd",
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "gemini_api_key",
        "financia_service_token",
        "nit",
        "nombre",
        "correo",
        "email",
        "documento",
        "contenido",
        "soporte",
        "body",
        "payload",
    }
)

VALOR_REDACTADO = "[REDACTADO]"


def redactar_evento(
    logger: Any,
    nombre_metodo: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """Procesador de structlog que enmascara claves sensibles."""

    del logger, nombre_metodo
    for clave in tuple(event_dict):
        if clave.lower() in CLAVES_SENSIBLES:
            event_dict[clave] = VALOR_REDACTADO
    return event_dict
