"""Caso de uso: registrar un Donante (RF-01)."""

from __future__ import annotations

from uuid import UUID

from financia.contexts.gestion_fondos.application.ports import DonanteRepository
from financia.contexts.gestion_fondos.domain.donante import Donante
from financia.contexts.gestion_fondos.domain.nit import NIT
from financia.shared.domain.errors import SolicitudInvalidaError
from financia.shared.domain.ids import nuevo_id


class RegistrarDonante:
    """Crea el agregado Donante con NIT validado y único por organización."""

    def __init__(self, donantes: DonanteRepository) -> None:
        self._donantes = donantes

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        usuario_id: UUID,
        nit: str,
        razon_social: str,
        tipo_donante: str,
    ) -> Donante:
        try:
            numero = NIT.desde(nit)
        except ValueError as exc:
            raise SolicitudInvalidaError(str(exc)) from exc
        try:
            donante = Donante(
                id=nuevo_id(),
                organizacion_id=organizacion_id,
                nit=numero,
                razon_social=razon_social,
                tipo_donante=tipo_donante,
                creado_por=usuario_id,
            )
        except ValueError as exc:
            raise SolicitudInvalidaError(str(exc)) from exc
        await self._donantes.guardar(donante)
        return donante
