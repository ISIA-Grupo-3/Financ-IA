"""Caso de uso: confirmar un Gasto con validación de saldo y vigencia (RF-06)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from financia.contexts.ejecucion_gastos.application.ports import (
    ConvenioEjecucion,
    ConvenioEjecucionPort,
    GastoRepository,
)
from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.events import GastoConfirmado
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.imputacion import Imputacion
from financia.contexts.ejecucion_gastos.domain.soporte import Proveedor
from financia.shared.domain.errors import (
    NoEncontradoError,
    SolicitudInvalidaError,
)
from financia.shared.domain.nit import NIT


@dataclass(frozen=True, slots=True)
class CorreccionConfirmacion:
    """Correcciones humanas permitidas antes de confirmar (RF-06)."""

    rubro_id: UUID
    convenio_id: UUID | None = None
    valor: Decimal | None = None
    fecha_soporte: date | None = None
    proveedor_nombre: str | None = None
    proveedor_nit: str | None = None
    es_administrativo: bool | None = None


@dataclass(frozen=True, slots=True)
class ConfirmacionResultado:
    """Resultado transaccional de la Confirmación."""

    gasto: Gasto
    evento: GastoConfirmado
    convenio: ConvenioEjecucion


class ConfirmarGasto:
    """Acepta o corrige la propuesta y confirma con las invariantes del Convenio."""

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
        correccion: CorreccionConfirmacion,
    ) -> ConfirmacionResultado:
        gasto = await self._gastos.obtener(organizacion_id, gasto_id)
        if gasto is None:
            raise NoEncontradoError("No existe el Gasto en la organización.")

        convenio_id = correccion.convenio_id or gasto.convenio_id
        convenio = await self._convenios.obtener(
            organizacion_id, convenio_id
        )
        if convenio is None:
            raise NoEncontradoError("No existe el Convenio en la organización.")
        rubro = convenio.rubro(correccion.rubro_id)
        if rubro is None:
            raise NoEncontradoError(
                "No existe el Rubro en el Convenio indicado."
            )

        proveedor: Proveedor | None = None
        if (
            correccion.proveedor_nombre is not None
            or correccion.proveedor_nit is not None
        ):
            try:
                nit = (
                    NIT.desde(correccion.proveedor_nit)
                    if correccion.proveedor_nit is not None
                    else gasto.proveedor.nit
                )
                proveedor = Proveedor(
                    nombre=(
                        correccion.proveedor_nombre
                        if correccion.proveedor_nombre is not None
                        else gasto.proveedor.nombre
                    ),
                    nit=nit,
                )
            except ValueError as exc:
                raise SolicitudInvalidaError(str(exc)) from exc

        try:
            valor = (
                Dinero.desde(correccion.valor)
                if correccion.valor is not None
                else None
            )
            gasto.actualizar(
                convenio_id=convenio_id,
                valor=valor,
                fecha_soporte=correccion.fecha_soporte,
                proveedor=proveedor,
                es_administrativo=correccion.es_administrativo,
            )
            gasto.asignar_imputacion(
                Imputacion(
                    convenio_id=convenio_id, rubro_codigo=rubro.codigo
                ),
                rubro_id=rubro.id,
            )
        except ValueError as exc:
            raise SolicitudInvalidaError(str(exc)) from exc

        evento = gasto.confirmar(usuario_id)
        convenio_actualizado = await self._convenios.registrar_ejecucion(
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            rubro_id=rubro.id,
            valor=gasto.valor,
            fecha_soporte=gasto.fecha_soporte,
            es_administrativo=gasto.es_administrativo,
        )
        await self._gastos.guardar(gasto)
        return ConfirmacionResultado(
            gasto=gasto, evento=evento, convenio=convenio_actualizado
        )
