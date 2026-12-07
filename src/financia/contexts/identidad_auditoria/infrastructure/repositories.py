"""Adaptadores SQLAlchemy de IdentidadAuditoria."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.identidad_auditoria.domain.organizacion import (
    Organizacion,
)
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    ActorTipo,
    RegistroAuditoria,
)
from financia.contexts.identidad_auditoria.domain.usuario import Rol, Usuario
from financia.contexts.identidad_auditoria.infrastructure.models import (
    OrganizacionModel,
    RegistroAuditoriaModel,
    UsuarioModel,
)


class OrganizacionSqlAlchemyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, organizacion: Organizacion) -> None:
        modelo = await self._session.get(OrganizacionModel, organizacion.id)
        if modelo is None:
            self._session.add(
                OrganizacionModel(
                    id=organizacion.id,
                    nombre=organizacion.nombre,
                    created_at=organizacion.created_at,
                )
            )
        else:
            modelo.nombre = organizacion.nombre
        await self._session.flush()

    async def obtener(self, organizacion_id: UUID) -> Organizacion | None:
        modelo = await self._session.get(OrganizacionModel, organizacion_id)
        if modelo is None:
            return None
        return Organizacion(
            id=modelo.id,
            nombre=modelo.nombre,
            created_at=modelo.created_at,
        )


class UsuarioSqlAlchemyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, usuario: Usuario) -> None:
        modelo = await self._session.get(UsuarioModel, usuario.id)
        if modelo is None:
            self._session.add(
                UsuarioModel(
                    id=usuario.id,
                    organizacion_id=usuario.organizacion_id,
                    nombre=usuario.nombre,
                    email=usuario.email,
                    rol=usuario.rol.value,
                    activo=usuario.activo,
                    created_at=usuario.created_at,
                )
            )
        else:
            modelo.nombre = usuario.nombre
            modelo.email = usuario.email
            modelo.rol = usuario.rol.value
            modelo.activo = usuario.activo
        await self._session.flush()

    async def obtener(
        self, organizacion_id: UUID, usuario_id: UUID
    ) -> Usuario | None:
        modelo = (
            await self._session.execute(
                select(UsuarioModel).where(
                    UsuarioModel.id == usuario_id,
                    UsuarioModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return self._a_dominio(modelo)

    async def listar(self, organizacion_id: UUID) -> list[Usuario]:
        modelos = (
            await self._session.execute(
                select(UsuarioModel)
                .where(UsuarioModel.organizacion_id == organizacion_id)
                .order_by(UsuarioModel.nombre)
            )
        ).scalars()
        return [self._a_dominio(modelo) for modelo in modelos]

    @staticmethod
    def _a_dominio(modelo: UsuarioModel) -> Usuario:
        return Usuario(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            nombre=modelo.nombre,
            email=modelo.email,
            rol=Rol(modelo.rol),
            activo=modelo.activo,
            created_at=modelo.created_at,
        )


class AuditoriaSqlAlchemyRepository:
    """Solo anexado: no hay update ni delete (INV-AUD-01)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def anexar(self, registro: RegistroAuditoria) -> None:
        self._session.add(
            RegistroAuditoriaModel(
                id=registro.id,
                organizacion_id=registro.organizacion_id,
                usuario_id=registro.usuario_id,
                actor_tipo=registro.actor_tipo.value,
                accion=registro.accion,
                entidad=registro.entidad,
                entidad_id=registro.entidad_id,
                cambios=dict(registro.cambios),
                request_id=registro.request_id,
                trace_id=registro.trace_id,
                ocurrido_at=registro.ocurrido_at,
            )
        )
        await self._session.flush()

    async def obtener(
        self, organizacion_id: UUID, registro_id: UUID
    ) -> RegistroAuditoria | None:
        modelo = (
            await self._session.execute(
                select(RegistroAuditoriaModel).where(
                    RegistroAuditoriaModel.id == registro_id,
                    RegistroAuditoriaModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        return self._a_dominio(modelo) if modelo else None

    async def listar(
        self,
        organizacion_id: UUID,
        *,
        entidad: str | None = None,
        entidad_id: UUID | None = None,
        accion: str | None = None,
        actor_tipo: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
        limite: int = 100,
        offset: int = 0,
    ) -> list[RegistroAuditoria]:
        consulta = self._consulta_filtrada(
            organizacion_id,
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            actor_tipo=actor_tipo,
            desde=desde,
            hasta=hasta,
        )
        modelos = (
            await self._session.execute(
                consulta.order_by(
                    RegistroAuditoriaModel.ocurrido_at.desc(),
                    RegistroAuditoriaModel.id.desc(),
                )
                .limit(limite)
                .offset(offset)
            )
        ).scalars()
        return [self._a_dominio(modelo) for modelo in modelos]

    async def contar(
        self,
        organizacion_id: UUID,
        *,
        entidad: str | None = None,
        entidad_id: UUID | None = None,
        accion: str | None = None,
        actor_tipo: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
    ) -> int:
        consulta = self._consulta_filtrada(
            organizacion_id,
            entidad=entidad,
            entidad_id=entidad_id,
            accion=accion,
            actor_tipo=actor_tipo,
            desde=desde,
            hasta=hasta,
        )
        total = await self._session.scalar(
            select(func.count()).select_from(consulta.subquery())
        )
        return int(total or 0)

    @staticmethod
    def _consulta_filtrada(
        organizacion_id: UUID,
        *,
        entidad: str | None = None,
        entidad_id: UUID | None = None,
        accion: str | None = None,
        actor_tipo: str | None = None,
        desde: datetime | None = None,
        hasta: datetime | None = None,
    ):
        consulta = select(RegistroAuditoriaModel).where(
            RegistroAuditoriaModel.organizacion_id == organizacion_id
        )
        if entidad is not None:
            consulta = consulta.where(RegistroAuditoriaModel.entidad == entidad)
        if entidad_id is not None:
            consulta = consulta.where(
                RegistroAuditoriaModel.entidad_id == entidad_id
            )
        if accion is not None:
            consulta = consulta.where(RegistroAuditoriaModel.accion == accion)
        if actor_tipo is not None:
            consulta = consulta.where(
                RegistroAuditoriaModel.actor_tipo == actor_tipo
            )
        if desde is not None:
            consulta = consulta.where(RegistroAuditoriaModel.ocurrido_at >= desde)
        if hasta is not None:
            consulta = consulta.where(RegistroAuditoriaModel.ocurrido_at <= hasta)
        return consulta

    @staticmethod
    def _a_dominio(modelo: RegistroAuditoriaModel) -> RegistroAuditoria:
        return RegistroAuditoria(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            usuario_id=modelo.usuario_id,
            actor_tipo=ActorTipo(modelo.actor_tipo),
            accion=modelo.accion,
            entidad=modelo.entidad,
            entidad_id=modelo.entidad_id,
            cambios=modelo.cambios,
            request_id=modelo.request_id,
            trace_id=modelo.trace_id,
            ocurrido_at=modelo.ocurrido_at,
        )
