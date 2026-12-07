"""Errores propios de la capa anticorrupción del proveedor LLM.

No son códigos de negocio del contrato: la capa de resiliencia los traduce a
`LLM_NO_DISPONIBLE` (503) cuando corresponde.
"""

from __future__ import annotations


class ErrorLLM(Exception):
    """Fallo del proveedor LLM con semántica de reintento explícita."""

    reintentable = True


class ProveedorNoDisponibleError(ErrorLLM):
    """El proveedor respondió 5xx, 429 o no fue posible conectarse."""


class TiempoAgotadoError(ErrorLLM):
    """La llamada excedió el timeout configurado."""


class RespuestaInvalidaError(ErrorLLM):
    """La salida estructurada no validó ni siquiera tras la corrección."""

    reintentable = False


class CircuitoAbiertoError(ErrorLLM):
    """El circuit breaker suspendió la llamada sin tocar al proveedor."""

    reintentable = False
