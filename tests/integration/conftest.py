"""Limpieza de los datos creados por las pruebas de integración.

Las pruebas usan organizaciones aleatorias para no colisionar; al terminar se
eliminan en orden inverso a las claves foráneas, preservando el seed C4.
"""

from __future__ import annotations

import pytest_asyncio
from sqlalchemy import text

_TABLAS_CON_TENANT = (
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


@pytest_asyncio.fixture(autouse=True)
async def limpiar_datos_de_prueba(fabrica_sesiones):
    yield
    async with fabrica_sesiones() as session:
        for tabla in _TABLAS_CON_TENANT:
            await session.execute(
                text(
                    f"DELETE FROM {tabla} "
                    "WHERE organizacion_id NOT IN "
                    "(SELECT id FROM identidad.organizaciones)"
                )
            )
        await session.commit()
