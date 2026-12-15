"""Limpieza común de datos creados por pruebas de integración y concurrencia."""

from __future__ import annotations

from sqlalchemy import text

from tests.identidad import PREFIJO_ORG_PRUEBA

TABLAS_CON_TENANT = (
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


async def limpiar_organizaciones_de_prueba(fabrica_sesiones) -> None:
    async with fabrica_sesiones() as session:
        for tabla in TABLAS_CON_TENANT:
            await session.execute(
                text(
                    f"DELETE FROM {tabla} "
                    "WHERE organizacion_id NOT IN "
                    "(SELECT id FROM identidad.organizaciones)"
                )
            )
        # Organizaciones sembradas por tests/identidad.py (SEG-08): sus
        # datos sí están en identidad.organizaciones, se borran por nombre.
        sembradas = (
            await session.execute(
                text(  # noqa: S608
                    "SELECT id FROM identidad.organizaciones "
                    f"WHERE nombre LIKE '{PREFIJO_ORG_PRUEBA} %'"
                )
            )
        ).scalars().all()
        if sembradas:
            ids = ", ".join(f"'{org}'" for org in sembradas)
            for tabla in TABLAS_CON_TENANT:
                await session.execute(
                    text(  # noqa: S608
                        f"DELETE FROM {tabla} "
                        f"WHERE organizacion_id IN ({ids})"
                    )
                )
            await session.execute(
                text(  # noqa: S608
                    "DELETE FROM identidad.organizaciones "
                    f"WHERE id IN ({ids})"
                )
            )
        await session.commit()
