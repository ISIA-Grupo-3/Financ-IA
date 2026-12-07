"""Adaptador de lectura del puerto `RubroResolver`.

Lee la tabla `fondos.rubros` sin importar `domain` ni `application` de
GestionFondos; el contrato publicado es `RubroReferencia` (E2-03).
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.ejecucion_gastos.application.ports import RubroReferencia
from financia.contexts.gestion_fondos.infrastructure.models import RubroModel


class RubroResolverSqlAlchemy:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obtener(
        self, organizacion_id: UUID, rubro_id: UUID
    ) -> RubroReferencia | None:
        modelo = (
            await self._session.execute(
                select(RubroModel).where(
                    RubroModel.id == rubro_id,
                    RubroModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return RubroReferencia(
            id=modelo.id,
            convenio_id=modelo.convenio_id,
            codigo=modelo.codigo,
        )
