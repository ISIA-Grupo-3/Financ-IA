"""Caso de uso: extraer un Soporte con el proveedor LLM (RF-04)."""

from __future__ import annotations

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.ports import LLMProvider


class ExtraerSoporte:
    """Delega en el puerto; la validación estructurada vive en el adaptador."""

    def __init__(self, proveedor: LLMProvider) -> None:
        self._proveedor = proveedor

    async def ejecutar(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        return await self._proveedor.extraer(solicitud)
