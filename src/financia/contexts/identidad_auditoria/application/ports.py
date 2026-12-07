"""Puertos de repositorio de IdentidadAuditoria."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from financia.contexts.identidad_auditoria.domain.organizacion import (
    Organizacion,
)
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    RegistroAuditoria,
)
from financia.contexts.identidad_auditoria.domain.usuario import Usuario


class OrganizacionRepository(Protocol):
    async def guardar(self, organizacion: Organizacion) -> None: ...

    async def obtener(self, organizacion_id: UUID) -> Organizacion | None: ...


class UsuarioRepository(Protocol):
    async def guardar(self, usuario: Usuario) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, usuario_id: UUID
    ) -> Usuario | None: ...

    async def listar(self, organizacion_id: UUID) -> list[Usuario]: ...


class AuditoriaRepository(Protocol):
    async def anexar(self, registro: RegistroAuditoria) -> None:
        """Solo anexado: no existe operación de actualización ni borrado."""

    async def obtener(
        self, organizacion_id: UUID, registro_id: UUID
    ) -> RegistroAuditoria | None: ...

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
    ) -> list[RegistroAuditoria]: ...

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
    ) -> int: ...
