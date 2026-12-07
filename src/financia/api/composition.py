"""Raíz de composición de la API: une contextos sin romper sus fronteras.

Este módulo es el único lugar donde la capa HTTP conoce a la vez el dominio de
GestionFondos y los puertos de EjecucionGastos. Los contextos siguen sin
importar ``domain`` ni ``application`` de otro contexto (E2-03).
"""

from __future__ import annotations

import asyncio
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.ejecucion_gastos.application.ports import (
    ConvenioEjecucion,
    ConvenioReferencia,
    RubroEjecucion,
)
from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.infrastructure.models import ConvenioModel
from financia.contexts.gestion_fondos.infrastructure.repositories import (
    ConvenioSqlAlchemyRepository,
)
from financia.shared.domain.errors import (
    ConflictoConcurrenciaError,
    NoEncontradoError,
)

_REINTENTOS_CONCURRENCIA = 4


class ConvenioResolverAdapter:
    """Implementa ``ConvenioResolver`` leyendo el tenant en la misma sesión."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioReferencia | None:
        modelo = (
            await self._session.execute(
                select(ConvenioModel).where(
                    ConvenioModel.id == convenio_id,
                    ConvenioModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return ConvenioReferencia(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            nombre=modelo.nombre,
        )


class ConvenioEjecucionAdapter:
    """Implementa ``ConvenioEjecucionPort`` sobre el agregado Convenio."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._convenios = ConvenioSqlAlchemyRepository(session)

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioEjecucion | None:
        convenio = await self._convenios.obtener(organizacion_id, convenio_id)
        return _snapshot(convenio) if convenio is not None else None

    async def registrar_ejecucion(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID,
        valor: Dinero,
        fecha_soporte: date,
        es_administrativo: bool,
    ) -> ConvenioEjecucion:
        return await self._aplicar(
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            rubro_id=rubro_id,
            accion=lambda convenio, rubro: convenio.registrar_ejecucion(
                rubro,
                valor,
                fecha_soporte,
                es_administrativo=es_administrativo,
            ),
        )

    async def liberar_ejecucion(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID,
        valor: Dinero,
        es_administrativo: bool,
    ) -> ConvenioEjecucion:
        return await self._aplicar(
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            rubro_id=rubro_id,
            accion=lambda convenio, rubro: convenio.liberar_ejecucion(
                rubro, valor, es_administrativo=es_administrativo
            ),
        )

    async def _aplicar(self, *, organizacion_id, convenio_id, rubro_id, accion):
        for intento in range(_REINTENTOS_CONCURRENCIA):
            convenio = await self._convenios.obtener(
                organizacion_id, convenio_id
            )
            if convenio is None:
                raise NoEncontradoError(
                    "No existe el Convenio en la organización."
                )
            rubro = next(
                (item for item in convenio.rubros if item.id == rubro_id),
                None,
            )
            if rubro is None:
                raise NoEncontradoError(
                    "No existe el Rubro en el Convenio indicado."
                )
            accion(convenio, rubro)
            try:
                await self._convenios.guardar(convenio)
            except ConflictoConcurrenciaError:
                if intento == _REINTENTOS_CONCURRENCIA - 1:
                    raise
                await asyncio.sleep(0.01 * (2**intento))
                continue
            return _snapshot(convenio)
        raise ConflictoConcurrenciaError(
            "No fue posible actualizar el Convenio; reintente."
        )


def _snapshot(convenio: Convenio) -> ConvenioEjecucion:
    return ConvenioEjecucion(
        id=convenio.id,
        organizacion_id=convenio.organizacion_id,
        monto=convenio.monto,
        vigencia_inicio=convenio.vigencia.inicio,
        vigencia_fin=convenio.vigencia.fin,
        porcentaje_administrativo=convenio.porcentaje_administrativo,
        ejecutado_administrativo=convenio.ejecutado_administrativo,
        version=convenio.version,
        rubros=tuple(
            RubroEjecucion(
                id=rubro.id,
                codigo=rubro.codigo,
                nombre=rubro.nombre,
                tope=rubro.tope,
                ejecutado=rubro.ejecutado,
            )
            for rubro in convenio.rubros
        ),
    )


def dinero_a_texto(valor: Dinero | Decimal | None) -> str | None:
    """Serializa dinero como string decimal de dos posiciones."""

    if valor is None:
        return None
    if isinstance(valor, Dinero):
        return str(valor)
    return f"{Decimal(valor):.2f}"
