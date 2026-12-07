"""Adaptadores SQLAlchemy de RendicionCuentas."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.contexts.rendicion_cuentas.domain.informe_ejecucion import (
    InformeEjecucion,
)
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.contexts.rendicion_cuentas.infrastructure.models import (
    InformeEjecucionModel,
    LineaInformeModel,
)
from financia.shared.domain.nit import NIT


class InformeSqlAlchemyRepository:
    """Persiste informes emitidos (inmutables) y sus líneas snapshot."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, informe: InformeEjecucion) -> None:
        existente = await self._session.get(InformeEjecucionModel, informe.id)
        if existente is not None:
            return
        self._session.add(
            InformeEjecucionModel(
                id=informe.id,
                organizacion_id=informe.organizacion_id,
                convenio_id=informe.convenio_id,
                fecha_corte=informe.fecha_corte,
                total=informe.total.como_decimal(),
                estado=informe.estado,
                hash_pdf=informe.hash_pdf,
                pdf=informe.pdf,
                emitido_at=informe.emitido_at,
                created_by=informe.creado_por,
            )
        )
        await self._session.flush()
        for linea in informe.lineas:
            self._session.add(
                LineaInformeModel(
                    id=linea.id,
                    organizacion_id=informe.organizacion_id,
                    informe_id=informe.id,
                    gasto_id=linea.gasto_id,
                    rubro_id=linea.rubro_id,
                    fecha_soporte=linea.fecha_soporte,
                    valor=linea.valor.como_decimal(),
                    proveedor_nombre=linea.proveedor_nombre,
                    proveedor_nit=linea.proveedor_nit.valor,
                    soporte_id=linea.soporte_id,
                    soporte_nombre_archivo=linea.soporte_nombre_archivo,
                    soporte_hash_sha256=linea.soporte_hash_sha256,
                )
            )
        await self._session.flush()

    async def obtener(
        self, organizacion_id: UUID, informe_id: UUID
    ) -> InformeEjecucion | None:
        modelo = (
            await self._session.execute(
                select(InformeEjecucionModel).where(
                    InformeEjecucionModel.id == informe_id,
                    InformeEjecucionModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return await self._a_dominio(modelo)

    async def buscar_por_convenio_fecha(
        self, organizacion_id: UUID, convenio_id: UUID, fecha_corte: date
    ) -> InformeEjecucion | None:
        modelo = (
            await self._session.execute(
                select(InformeEjecucionModel).where(
                    InformeEjecucionModel.organizacion_id == organizacion_id,
                    InformeEjecucionModel.convenio_id == convenio_id,
                    InformeEjecucionModel.fecha_corte == fecha_corte,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return await self._a_dominio(modelo)

    async def listar(
        self, organizacion_id: UUID, convenio_id: UUID | None = None
    ) -> list[InformeEjecucion]:
        consulta = select(InformeEjecucionModel).where(
            InformeEjecucionModel.organizacion_id == organizacion_id
        )
        if convenio_id is not None:
            consulta = consulta.where(
                InformeEjecucionModel.convenio_id == convenio_id
            )
        modelos = (
            await self._session.execute(
                consulta.order_by(InformeEjecucionModel.fecha_corte.desc())
            )
        ).scalars()
        return [await self._a_dominio(modelo) for modelo in modelos]

    async def listar_por_convenio(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> list[InformeEjecucion]:
        return await self.listar(organizacion_id, convenio_id)

    async def _a_dominio(self, modelo: InformeEjecucionModel) -> InformeEjecucion:
        lineas = list(
            (
                await self._session.execute(
                    select(LineaInformeModel)
                    .where(LineaInformeModel.informe_id == modelo.id)
                    .order_by(LineaInformeModel.fecha_soporte)
                )
            ).scalars()
        )
        return InformeEjecucion(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            convenio_id=modelo.convenio_id,
            fecha_corte=modelo.fecha_corte,
            total=Dinero(modelo.total),
            hash_pdf=modelo.hash_pdf,
            pdf=modelo.pdf,
            creado_por=modelo.created_by,
            lineas=tuple(
                LineaInforme(
                    id=linea.id,
                    gasto_id=linea.gasto_id,
                    rubro_id=linea.rubro_id,
                    fecha_soporte=linea.fecha_soporte,
                    valor=Dinero(linea.valor),
                    proveedor_nombre=linea.proveedor_nombre,
                    proveedor_nit=NIT(linea.proveedor_nit),
                    soporte_id=linea.soporte_id,
                    soporte_nombre_archivo=linea.soporte_nombre_archivo,
                    soporte_hash_sha256=linea.soporte_hash_sha256,
                )
                for linea in lineas
            ),
            estado=modelo.estado,
            emitido_at=modelo.emitido_at,
        )
