"""Limpieza común de datos creados por pruebas de integración y concurrencia."""

from __future__ import annotations

from sqlalchemy import text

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
        await session.commit()
