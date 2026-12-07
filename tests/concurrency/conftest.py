"""Limpieza de datos de las pruebas de concurrencia."""

from __future__ import annotations

import pytest_asyncio

from tests.db_cleanup import limpiar_organizaciones_de_prueba


@pytest_asyncio.fixture(autouse=True)
async def limpiar_datos_de_prueba(fabrica_sesiones):
    yield
    await limpiar_organizaciones_de_prueba(fabrica_sesiones)
