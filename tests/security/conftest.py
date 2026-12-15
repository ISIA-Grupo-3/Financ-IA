"""Fixtures de la batería de pruebas negativas de seguridad (SEG-04, specs/009).

Siembra organizaciones y usuarios REALES en ``identidad`` (vía los repositorios
del dominio) para que los ataques de V1 se ejecuten contra identidades
registradas — como lo haría un atacante con cuenta válida — y limpia los
tenants creados al terminar cada prueba.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import pytest_asyncio
from sqlalchemy import text

from financia.contexts.identidad_auditoria.domain.usuario import Rol
from tests.identidad import sembrar_identidad

# Token de servicio fijado por tests/conftest.py (FINANCIA_SERVICE_TOKEN).
TOKEN_SERVICIO = "test-service-token"

# Orden inverso a las claves foráneas (mismo convenio que tests/db_cleanup.py).
_TABLAS_CON_TENANT = (
    "shared.eventos_consumidos",
    "shared.outbox_eventos",
    "shared.idempotency_keys",
    "rendicion.lineas_informe",
    "rendicion.informes_ejecucion",
    "normativa.citas",
    "normativa.consultas_normativas",
    "asistencia.propuesta_campos",
    "asistencia.propuestas_extraccion",
    "ejecucion.soportes",
    "ejecucion.gastos",
    "fondos.rubros",
    "fondos.convenios",
    "fondos.donantes",
    "identidad.registros_auditoria",
    "identidad.usuarios",
)


@dataclass(frozen=True, slots=True)
class Tenant:
    """Identidad registrada de una organización de prueba."""

    organizacion_id: UUID
    usuario_id: UUID
    rol: str = "tesorero"

    def cabeceras(self, **overrides: str | None) -> dict[str, str]:
        """Cabeceras de identidad del tenant; los overrides simulan el ataque."""

        headers = {
            "X-Organizacion-Id": str(self.organizacion_id),
            "X-User-Id": str(self.usuario_id),
            "X-Rol": self.rol,
        }
        for clave, valor in overrides.items():
            if valor is None:
                headers.pop(clave, None)
            else:
                headers[clave] = valor
        return headers


@dataclass
class Sembrador:
    """Siembra tenants registrados y registra los ids para la limpieza."""

    fabrica: Any
    creados: list[UUID]

    async def tenant(
        self,
        *,
        rol: Rol | str = Rol.TESORERO,
        activo: bool = True,
    ) -> Tenant:
        rol_texto = rol.value if isinstance(rol, Rol) else rol
        organizacion_id, usuario_id = await sembrar_identidad(
            self.fabrica, rol=rol_texto, activo=activo
        )
        self.creados.append(organizacion_id)
        return Tenant(organizacion_id, usuario_id, rol_texto)


@pytest_asyncio.fixture
async def sembrador(
    fabrica_sesiones,
) -> AsyncIterator[Callable[..., Sembrador]]:
    """Fábrica de tenants registrados; limpia todo lo sembrado al final."""

    sembrador = Sembrador(fabrica=fabrica_sesiones, creados=[])
    yield sembrador
    if sembrador.creados:
        ids = ", ".join(f"'{org}'" for org in sembrador.creados)
        async with fabrica_sesiones() as session:
            for tabla in _TABLAS_CON_TENANT:
                await session.execute(
                    text(
                        f"DELETE FROM {tabla} "  # noqa: S608
                        f"WHERE organizacion_id IN ({ids})"
                    )
                )
            await session.execute(
                text(
                    "DELETE FROM identidad.organizaciones "  # noqa: S608
                    f"WHERE id IN ({ids})"
                )
            )
            await session.commit()


@pytest_asyncio.fixture
async def tenant_valido(sembrador: Sembrador) -> Tenant:
    """Organización + usuario tesorero registrados (la víctima)."""

    return await sembrador.tenant()


@pytest_asyncio.fixture
async def tenant_atacante(sembrador: Sembrador) -> Tenant:
    """Segunda organización + usuario registrados (el atacante)."""

    return await sembrador.tenant()
