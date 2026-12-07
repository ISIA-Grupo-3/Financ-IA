"""Caso de uso: generar un Informe de ejecución inmutable (RF-11)."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from uuid import UUID

from financia.contexts.rendicion_cuentas.application.ports import (
    DatosInforme,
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
from financia.shared.domain.ids import ahora_utc, nuevo_id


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
        emitido_at = ahora_utc()
        hash_contenido = _hash_contenido(
            datos=datos,
            informe_id=informe_id,
            fecha_corte=fecha_corte,
            emitido_at=emitido_at,
            lineas=lineas,
            total=total,
        )
        pdf = self._pdf.generar(
            informe_id=informe_id,
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            convenio_nombre=datos.convenio_nombre,
            esal_nombre=datos.esal_nombre,
            donante_nombre=datos.donante_nombre,
            donante_nit=datos.donante_nit,
            convenio_monto=datos.convenio_monto,
            porcentaje_administrativo=datos.porcentaje_administrativo,
            ejecutado_administrativo=datos.ejecutado_administrativo,
            fecha_corte=fecha_corte,
            emitido_at=emitido_at,
            hash_contenido=hash_contenido,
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
            emitido_at=emitido_at,
        )
        await self._informes.guardar(informe)
        return ResultadoInforme(informe=informe, saldos=datos.saldos)


def _hash_contenido(
    *,
    datos: DatosInforme,
    informe_id: UUID,
    fecha_corte: date,
    emitido_at: datetime,
    lineas: tuple[LineaInforme, ...],
    total,  # type: ignore[no-untyped-def]
) -> str:
    """SHA-256 del contenido de negocio, independiente de los bytes del PDF."""

    contenido = {
        "informeId": str(informe_id),
        "organizacion": datos.esal_nombre,
        "convenio": {
            "id": str(datos.convenio_id),
            "nombre": datos.convenio_nombre,
            "monto": str(datos.convenio_monto),
            "porcentajeAdministrativo": str(
                datos.porcentaje_administrativo
            ),
            "ejecutadoAdministrativo": str(datos.ejecutado_administrativo),
        },
        "donante": {
            "nombre": datos.donante_nombre,
            "nit": datos.donante_nit.valor,
        },
        "fechaCorte": fecha_corte.isoformat(),
        "emitidoAt": emitido_at.isoformat(),
        "total": str(total),
        "lineas": [
            {
                "gastoId": str(linea.gasto_id),
                "rubroId": str(linea.rubro_id),
                "fechaSoporte": linea.fecha_soporte.isoformat(),
                "valor": str(linea.valor),
                "proveedorNombre": linea.proveedor_nombre,
                "proveedorNit": linea.proveedor_nit.valor,
                "soporteId": str(linea.soporte_id),
                "soporteNombreArchivo": linea.soporte_nombre_archivo,
                "soporteHashSha256": linea.soporte_hash_sha256,
            }
            for linea in lineas
        ],
        "saldos": [
            {
                "rubroId": str(saldo.rubro_id),
                "codigo": saldo.codigo,
                "nombre": saldo.nombre,
                "tope": str(saldo.tope),
                "ejecutadoHastaCorte": str(saldo.ejecutado_hasta_corte),
                "saldoDisponible": str(saldo.saldo_disponible),
            }
            for saldo in datos.saldos
        ],
    }
    canonical = json.dumps(
        contenido,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _cero():  # type: ignore[no-untyped-def]
    from financia.contexts.rendicion_cuentas.domain.dinero import Dinero

    return Dinero.cero()
