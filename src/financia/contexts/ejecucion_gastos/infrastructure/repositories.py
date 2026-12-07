"""Adaptadores SQLAlchemy de los puertos de EjecucionGastos."""

from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.ejecucion_gastos.application.ports import RubroResolver
from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.estado_gasto import EstadoGasto
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.imputacion import Imputacion
from financia.contexts.ejecucion_gastos.domain.soporte import (
    DocumentoSoporte,
    Proveedor,
)
from financia.contexts.ejecucion_gastos.infrastructure.models import (
    GastoModel,
    SoporteModel,
)
from financia.shared.domain.ids import nuevo_id
from financia.shared.domain.nit import NIT


class GastoSqlAlchemyRepository:
    """Persiste Gasto + Soporte y reconstruye la Imputación por puerto."""

    def __init__(
        self,
        session: AsyncSession,
        rubro_resolver: RubroResolver | None = None,
    ) -> None:
        self._session = session
        self._rubro_resolver = rubro_resolver

    async def guardar(self, gasto: Gasto) -> None:
        modelo = await self._session.get(GastoModel, gasto.id)
        if modelo is None:
            modelo = GastoModel(
                id=gasto.id,
                organizacion_id=gasto.organizacion_id,
                convenio_id=gasto.convenio_id,
                rubro_id=gasto.rubro_id,
                propuesta_id=gasto.propuesta_id,
                valor=gasto.valor.como_decimal(),
                fecha_soporte=gasto.fecha_soporte,
                proveedor_nombre=gasto.proveedor.nombre,
                proveedor_nit=gasto.proveedor.nit.valor,
                es_administrativo=gasto.es_administrativo,
                estado=gasto.estado.value,
                motivo_anulacion=gasto.motivo_anulacion,
                confirmado_at=gasto.confirmado_at,
                confirmado_por=gasto.confirmado_por,
                anulado_at=gasto.anulado_at,
                anulado_por=gasto.anulado_por,
                created_at=gasto.creado_at,
                created_by=gasto.creado_por,
            )
            self._session.add(modelo)
        else:
            modelo.convenio_id = gasto.convenio_id
            modelo.rubro_id = gasto.rubro_id
            modelo.propuesta_id = gasto.propuesta_id
            modelo.valor = gasto.valor.como_decimal()
            modelo.fecha_soporte = gasto.fecha_soporte
            modelo.proveedor_nombre = gasto.proveedor.nombre
            modelo.proveedor_nit = gasto.proveedor.nit.valor
            modelo.es_administrativo = gasto.es_administrativo
            modelo.estado = gasto.estado.value
            modelo.motivo_anulacion = gasto.motivo_anulacion
            modelo.confirmado_at = gasto.confirmado_at
            modelo.confirmado_por = gasto.confirmado_por
            modelo.anulado_at = gasto.anulado_at
            modelo.anulado_por = gasto.anulado_por
        await self._session.flush()
        await self._guardar_soporte(gasto)

    async def _guardar_soporte(self, gasto: Gasto) -> None:
        soporte = gasto.soporte
        if soporte is None:
            return
        if soporte.contenido is None:
            raise ValueError(
                "La persistencia de un Soporte exige su contenido binario"
            )
        modelo = (
            await self._session.execute(
                select(SoporteModel).where(SoporteModel.gasto_id == gasto.id)
            )
        ).scalar_one_or_none()
        if modelo is None:
            self._session.add(
                SoporteModel(
                    id=nuevo_id(),
                    organizacion_id=gasto.organizacion_id,
                    gasto_id=gasto.id,
                    nombre_archivo=soporte.nombre_archivo,
                    content_type=soporte.content_type,
                    tamano_bytes=soporte.tamano_bytes,
                    hash_sha256=soporte.hash_sha256,
                    contenido=soporte.contenido,
                )
            )
        else:
            modelo.nombre_archivo = soporte.nombre_archivo
            modelo.content_type = soporte.content_type
            modelo.tamano_bytes = soporte.tamano_bytes
            modelo.hash_sha256 = soporte.hash_sha256
            modelo.contenido = soporte.contenido
        await self._session.flush()

    async def obtener(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> Gasto | None:
        modelo = (
            await self._session.execute(
                select(GastoModel).where(
                    GastoModel.id == gasto_id,
                    GastoModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        soporte = await self._soporte_de(gasto_id)
        imputacion = await self._imputacion_de(modelo)
        return self._a_dominio(modelo, soporte, imputacion)

    async def listar(
        self,
        organizacion_id: UUID,
        *,
        convenio_id: UUID | None = None,
        rubro_id: UUID | None = None,
        estado: EstadoGasto | None = None,
        desde: date | None = None,
        hasta: date | None = None,
    ) -> list[Gasto]:
        consulta = select(GastoModel).where(
            GastoModel.organizacion_id == organizacion_id
        )
        if convenio_id is not None:
            consulta = consulta.where(GastoModel.convenio_id == convenio_id)
        if rubro_id is not None:
            consulta = consulta.where(GastoModel.rubro_id == rubro_id)
        if estado is not None:
            consulta = consulta.where(GastoModel.estado == estado.value)
        if desde is not None:
            consulta = consulta.where(GastoModel.fecha_soporte >= desde)
        if hasta is not None:
            consulta = consulta.where(GastoModel.fecha_soporte <= hasta)
        modelos = list(
            (
                await self._session.execute(
                    consulta.order_by(GastoModel.fecha_soporte.desc())
                )
            ).scalars()
        )
        resultado: list[Gasto] = []
        for modelo in modelos:
            resultado.append(
                self._a_dominio(
                    modelo,
                    await self._soporte_de(modelo.id),
                    await self._imputacion_de(modelo),
                )
            )
        return resultado

    async def _soporte_de(self, gasto_id: UUID) -> DocumentoSoporte | None:
        modelo = (
            await self._session.execute(
                select(SoporteModel).where(SoporteModel.gasto_id == gasto_id)
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return DocumentoSoporte(
            nombre_archivo=modelo.nombre_archivo,
            content_type=modelo.content_type,
            tamano_bytes=modelo.tamano_bytes,
            hash_sha256=modelo.hash_sha256,
            contenido=modelo.contenido,
        )

    async def _imputacion_de(self, modelo: GastoModel) -> Imputacion | None:
        if modelo.rubro_id is None or self._rubro_resolver is None:
            return None
        rubro = await self._rubro_resolver.obtener(
            modelo.organizacion_id, modelo.rubro_id
        )
        if rubro is None:
            return None
        return Imputacion(
            convenio_id=modelo.convenio_id, rubro_codigo=rubro.codigo
        )

    @staticmethod
    def _a_dominio(
        modelo: GastoModel,
        soporte: DocumentoSoporte | None,
        imputacion: Imputacion | None,
    ) -> Gasto:
        return Gasto(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            convenio_id=modelo.convenio_id,
            valor=Dinero(modelo.valor),
            fecha_soporte=modelo.fecha_soporte,
            proveedor=Proveedor(
                nombre=modelo.proveedor_nombre,
                nit=NIT(modelo.proveedor_nit),
            ),
            creado_por=modelo.created_by,
            es_administrativo=modelo.es_administrativo,
            rubro_id=modelo.rubro_id,
            propuesta_id=modelo.propuesta_id,
            soporte=soporte,
            imputacion=imputacion,
            estado=EstadoGasto(modelo.estado),
            motivo_anulacion=modelo.motivo_anulacion,
            confirmado_at=modelo.confirmado_at,
            confirmado_por=modelo.confirmado_por,
            anulado_at=modelo.anulado_at,
            anulado_por=modelo.anulado_por,
            creado_at=modelo.created_at,
        )


class SoporteSqlAlchemyRepository:
    """Lectura de Soportes sin exponer el contenido en logs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obtener_por_gasto(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> DocumentoSoporte | None:
        modelo = (
            await self._session.execute(
                select(SoporteModel).where(
                    SoporteModel.gasto_id == gasto_id,
                    SoporteModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return DocumentoSoporte(
            nombre_archivo=modelo.nombre_archivo,
            content_type=modelo.content_type,
            tamano_bytes=modelo.tamano_bytes,
            hash_sha256=modelo.hash_sha256,
            contenido=modelo.contenido,
        )
