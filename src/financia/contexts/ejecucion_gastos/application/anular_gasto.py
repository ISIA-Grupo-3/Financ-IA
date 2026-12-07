"""Caso de uso: anular un Gasto Confirmado con motivo (RF-14)."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from financia.contexts.ejecucion_gastos.application.ports import (
    ConvenioEjecucion,
    ConvenioEjecucionPort,
    GastoRepository,
)
from financia.contexts.ejecucion_gastos.domain.events import GastoAnulado
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.shared.domain.errors import (
    NoEncontradoError,
    SolicitudInvalidaError,
)


@dataclass(frozen=True, slots=True)
class AnulacionResultado:
    """Resultado transaccional de la anulación."""

    gasto: Gasto
    evento: GastoAnulado
    convenio: ConvenioEjecucion


class AnularGasto:
    """Anula con motivo y libera el saldo del Rubro (INV-GAS-02)."""

    def __init__(
        self,
        gastos: GastoRepository,
        convenios: ConvenioEjecucionPort,
    ) -> None:
        self._gastos = gastos
        self._convenios = convenios

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        usuario_id: UUID,
        gasto_id: UUID,
        motivo: str,
    ) -> AnulacionResultado:
        gasto = await self._gastos.obtener(organizacion_id, gasto_id)
        if gasto is None:
            raise NoEncontradoError("No existe el Gasto en la organización.")
        if gasto.rubro_id is None:
            raise SolicitudInvalidaError(
                "El Gasto Confirmado no tiene Rubro para liberar."
            )

        try:
            evento = gasto.anular(motivo, usuario_id)
        except ValueError as exc:
            raise SolicitudInvalidaError(str(exc)) from exc

        convenio = await self._convenios.liberar_ejecucion(
            organizacion_id=organizacion_id,
            convenio_id=gasto.convenio_id,
            rubro_id=gasto.rubro_id,
            valor=gasto.valor,
            es_administrativo=gasto.es_administrativo,
        )
        await self._gastos.guardar(gasto)
        return AnulacionResultado(
            gasto=gasto, evento=evento, convenio=convenio
        )
