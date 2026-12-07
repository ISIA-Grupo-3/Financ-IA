"""Limpieza de los datos creados por las pruebas de integración.

Las pruebas usan organizaciones aleatorias para no colisionar; al terminar se
eliminan en orden inverso a las claves foráneas, preservando el seed C4.
"""

from __future__ import annotations

import pytest_asyncio

from tests.db_cleanup import limpiar_organizaciones_de_prueba


@pytest_asyncio.fixture(autouse=True)
async def limpiar_datos_de_prueba(fabrica_sesiones):
    yield
    await limpiar_organizaciones_de_prueba(fabrica_sesiones)
