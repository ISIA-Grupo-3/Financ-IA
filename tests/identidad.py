"""Siembra de identidades registradas para las pruebas (SEG-08, specs/009).

Desde el endurecimiento de ``obtener_actor``, toda petición a la API exige un
usuario registrado y activo en la organización declarada, con el rol de la
cabecera igual al registrado. Las pruebas siembran sus organizaciones y
usuarios con estos helpers (mismo patrón que ``scripts/seed.py``) y
``tests/db_cleanup`` los elimina por el prefijo del nombre.
"""

from __future__ import annotations

from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from financia.contexts.identidad_auditoria.domain.organizacion import (
    Organizacion,
)
from financia.contexts.identidad_auditoria.domain.usuario import Rol, Usuario
from financia.contexts.identidad_auditoria.infrastructure.repositories import (
    OrganizacionSqlAlchemyRepository,
    UsuarioSqlAlchemyRepository,
)

# Prefijo del nombre de las organizaciones de prueba: db_cleanup las borra.
PREFIJO_ORG_PRUEBA = "Org prueba"


async def sembrar_identidad(
    fabrica: async_sessionmaker[AsyncSession],
    *,
    rol: Rol | str = Rol.TESORERO,
    activo: bool = True,
) -> tuple[UUID, UUID]:
    """Crea una Organización y su Usuario registrados.

    Devuelve ``(organizacion_id, usuario_id)`` con el rol indicado; el
    usuario queda activo salvo que se pida lo contrario (pruebas de seguridad).
    """

    rol_texto = rol.value if isinstance(rol, Rol) else rol
    organizacion_id, usuario_id = uuid4(), uuid4()
    async with fabrica() as session:
        await OrganizacionSqlAlchemyRepository(session).guardar(
            Organizacion(
                id=organizacion_id,
                nombre=f"{PREFIJO_ORG_PRUEBA} {organizacion_id}",
            )
        )
        await UsuarioSqlAlchemyRepository(session).guardar(
            Usuario(
                id=usuario_id,
                organizacion_id=organizacion_id,
                nombre="Usuario de prueba",
                email=f"{usuario_id}@prueba.example",
                rol=Rol(rol_texto),
                activo=activo,
            )
        )
        await session.commit()
    return organizacion_id, usuario_id
