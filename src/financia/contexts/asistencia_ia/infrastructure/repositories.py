"""Adaptadores SQLAlchemy del puerto de AsistenciaIA."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.asistencia_ia.domain.campo_extraido import CampoExtraido
from financia.contexts.asistencia_ia.domain.confianza import Confianza
from financia.contexts.asistencia_ia.domain.dinero import Dinero
from financia.contexts.asistencia_ia.domain.propuesta_extraccion import (
    PropuestaExtraccion,
)
from financia.contexts.asistencia_ia.infrastructure.models import (
    PropuestaCampoModel,
    PropuestaExtraccionModel,
)


def _json_valor(valor: Any) -> Any:
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, UUID):
        return str(valor)
    return valor


class PropuestaSqlAlchemyRepository:
    """Persiste la Propuesta inmutable y sus campos con Confianza."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, propuesta: PropuestaExtraccion) -> None:
        existente = await self._session.get(PropuestaExtraccionModel, propuesta.id)
        if existente is not None:
            # INV-PRO-01: una propuesta emitida no se actualiza.
            return
        self._session.add(
            PropuestaExtraccionModel(
                id=propuesta.id,
                organizacion_id=propuesta.organizacion_id,
                gasto_id=propuesta.gasto_id,
                modelo=propuesta.modelo,
                version_prompt=propuesta.version_prompt,
                convenio_propuesto_id=propuesta.convenio_propuesto_id,
                rubro_propuesto_id=propuesta.rubro_propuesto_id,
                saldo_resultante=(
                    propuesta.saldo_resultante.como_decimal()
                    if propuesta.saldo_resultante is not None
                    else None
                ),
                emitida_at=propuesta.emitida_at,
            )
        )
        await self._session.flush()
        for campo in propuesta.campos:
            self._session.add(
                PropuestaCampoModel(
                    organizacion_id=propuesta.organizacion_id,
                    propuesta_id=propuesta.id,
                    campo=campo.campo,
                    valor=_json_valor(campo.valor),
                    confianza=campo.confianza.como_decimal(),
                )
            )
        await self._session.flush()

    async def obtener(
        self, organizacion_id: UUID, propuesta_id: UUID
    ) -> PropuestaExtraccion | None:
        modelo = (
            await self._session.execute(
                select(PropuestaExtraccionModel).where(
                    PropuestaExtraccionModel.id == propuesta_id,
                    PropuestaExtraccionModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        campos = list(
            (
                await self._session.execute(
                    select(PropuestaCampoModel)
                    .where(PropuestaCampoModel.propuesta_id == propuesta_id)
                    .order_by(PropuestaCampoModel.campo)
                )
            ).scalars()
        )
        return self._a_dominio(modelo, campos)

    async def listar_por_gasto(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> list[PropuestaExtraccion]:
        modelos = list(
            (
                await self._session.execute(
                    select(PropuestaExtraccionModel)
                    .where(
                        PropuestaExtraccionModel.organizacion_id == organizacion_id,
                        PropuestaExtraccionModel.gasto_id == gasto_id,
                    )
                    .order_by(PropuestaExtraccionModel.emitida_at)
                )
            ).scalars()
        )
        resultado: list[PropuestaExtraccion] = []
        for modelo in modelos:
            campos = list(
                (
                    await self._session.execute(
                        select(PropuestaCampoModel).where(
                            PropuestaCampoModel.propuesta_id == modelo.id
                        )
                    )
                ).scalars()
            )
            resultado.append(self._a_dominio(modelo, campos))
        return resultado

    @staticmethod
    def _a_dominio(
        modelo: PropuestaExtraccionModel, campos: list[PropuestaCampoModel]
    ) -> PropuestaExtraccion:
        return PropuestaExtraccion(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            gasto_id=modelo.gasto_id,
            modelo=modelo.modelo,
            version_prompt=modelo.version_prompt,
            campos=tuple(
                CampoExtraido(
                    campo=campo.campo,
                    valor=campo.valor,
                    confianza=Confianza(campo.confianza),
                )
                for campo in campos
            ),
            convenio_propuesto_id=modelo.convenio_propuesto_id,
            rubro_propuesto_id=modelo.rubro_propuesto_id,
            saldo_resultante=(
                Dinero(modelo.saldo_resultante)
                if modelo.saldo_resultante is not None
                else None
            ),
            emitida_at=modelo.emitida_at,
        )
