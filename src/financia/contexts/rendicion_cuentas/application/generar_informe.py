"""Caso de uso: generar un Informe de ejecución inmutable (RF-11)."""

from __future__ import annotations

import hashlib
from datetime import date
from uuid import UUID

from financia.contexts.rendicion_cuentas.application.ports import (
    FuenteInformePort,
    InformeRepository,
    PdfInformePort,
    ResultadoInforme,
)
from financia.contexts.rendicion_cuentas.domain.informe_ejecucion import (
    InformeEjecucion,
)
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.shared.domain.errors import NoEncontradoError, SolicitudInvalidaError
from financia.shared.domain.ids import nuevo_id


class GenerarInforme:
    """Emite una sola vez el Informe de un Convenio a una Fecha de corte."""

    def __init__(
        self,
        *,
        fuente: FuenteInformePort,
        informes: InformeRepository,
        pdf: PdfInformePort,
    ) -> None:
        self._fuente = fuente
        self._informes = informes
        self._pdf = pdf

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        fecha_corte: date,
        usuario_id: UUID,
    ) -> ResultadoInforme:
        existente = await self._informes.buscar_por_convenio_fecha(
            organizacion_id, convenio_id, fecha_corte
        )
        if existente is not None:
            saldos = await self._fuente.saldos(
                organizacion_id, convenio_id, existente.lineas
            )
            return ResultadoInforme(
                informe=existente, saldos=saldos, creado=False
            )

        datos = await self._fuente.obtener(
            organizacion_id, convenio_id, fecha_corte
        )
        if datos is None:
            raise NoEncontradoError(
                "No existe el Convenio solicitado en la organización."
            )
        lineas = tuple(
            LineaInforme(
                id=nuevo_id(),
                gasto_id=fuente.gasto_id,
                rubro_id=fuente.rubro_id,
                fecha_soporte=fuente.fecha_soporte,
                valor=fuente.valor,
                proveedor_nombre=fuente.proveedor_nombre,
                proveedor_nit=fuente.proveedor_nit,
                soporte_id=fuente.soporte_id,
                soporte_nombre_archivo=fuente.soporte_nombre_archivo,
                soporte_hash_sha256=fuente.soporte_hash_sha256,
            )
            for fuente in datos.lineas
        )
        total = sum((linea.valor for linea in lineas), _cero())
        informe_id = nuevo_id()
        pdf = self._pdf.generar(
            informe_id=informe_id,
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            convenio_nombre=datos.convenio_nombre,
            fecha_corte=fecha_corte,
            lineas=lineas,
            saldos=datos.saldos,
            total=total,
        )
        if not pdf:
            raise SolicitudInvalidaError(
                "No fue posible generar el PDF del Informe."
            )
        informe = InformeEjecucion.emitir(
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            fecha_corte=fecha_corte,
            lineas=lineas,
            hash_pdf=hashlib.sha256(pdf).hexdigest(),
            pdf=pdf,
            creado_por=usuario_id,
            informe_id=informe_id,
        )
        await self._informes.guardar(informe)
        return ResultadoInforme(informe=informe, saldos=datos.saldos)

def _cero():  # type: ignore[no-untyped-def]
    from financia.contexts.rendicion_cuentas.domain.dinero import Dinero

    return Dinero.cero()
