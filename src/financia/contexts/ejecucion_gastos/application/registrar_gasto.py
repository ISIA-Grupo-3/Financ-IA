"""Caso de uso: crear un Gasto Propuesto con su Soporte (RF-03)."""

from __future__ import annotations

import hashlib
from datetime import date
from decimal import Decimal
from uuid import UUID

from financia.contexts.ejecucion_gastos.application.ports import (
    ConvenioResolver,
    GastoRepository,
    RubroResolver,
)
from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.imputacion import Imputacion
from financia.contexts.ejecucion_gastos.domain.soporte import (
    TAMANO_MAXIMO_SOPORTE,
    DocumentoSoporte,
    Proveedor,
)
from financia.shared.domain.errors import (
    NoEncontradoError,
    SolicitudInvalidaError,
    SoporteInvalidoError,
)
from financia.shared.domain.ids import nuevo_id
from financia.shared.domain.nit import NIT

_CONTENT_TYPES = {
    "application/pdf": "application/pdf",
    "image/jpeg": "image/jpeg",
    "image/jpg": "image/jpeg",
    "image/png": "image/png",
}


class RegistrarGasto:
    """Crea el Gasto en estado Propuesto, sin ejecutar saldo."""

    def __init__(
        self,
        gastos: GastoRepository,
        convenios: ConvenioResolver,
        rubros: RubroResolver,
    ) -> None:
        self._gastos = gastos
        self._convenios = convenios
        self._rubros = rubros

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        usuario_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID | None,
        valor: Decimal,
        fecha_soporte: date,
        proveedor_nombre: str,
        proveedor_nit: str,
        es_administrativo: bool,
        nombre_archivo: str,
        content_type: str | None,
        contenido: bytes,
    ) -> Gasto:
        convenio = await self._convenios.obtener(organizacion_id, convenio_id)
        if convenio is None:
            raise NoEncontradoError("No existe el Convenio en la organización.")

        codigo_rubro: str | None = None
        if rubro_id is not None:
            rubro = await self._rubros.obtener(organizacion_id, rubro_id)
            if rubro is None:
                raise NoEncontradoError("No existe el Rubro en la organización.")
            if rubro.convenio_id != convenio_id:
                raise SolicitudInvalidaError(
                    "El Rubro no pertenece al Convenio indicado."
                )
            codigo_rubro = rubro.codigo

        tipo = _CONTENT_TYPES.get((content_type or "").lower())
        if tipo is None:
            raise SoporteInvalidoError(
                "El soporte debe ser PDF, JPG o PNG y no superar 10 MB."
            )
        if not contenido or len(contenido) > TAMANO_MAXIMO_SOPORTE:
            raise SoporteInvalidoError(
                "El soporte debe ser PDF, JPG o PNG y no superar 10 MB."
            )

        try:
            numero_nit = NIT.desde(proveedor_nit)
            soporte = DocumentoSoporte(
                nombre_archivo=nombre_archivo or "soporte",
                content_type=tipo,
                tamano_bytes=len(contenido),
                hash_sha256=hashlib.sha256(contenido).hexdigest(),
                contenido=contenido,
            )
            gasto = Gasto(
                id=nuevo_id(),
                organizacion_id=organizacion_id,
                convenio_id=convenio_id,
                valor=Dinero.desde(valor),
                fecha_soporte=fecha_soporte,
                proveedor=Proveedor(
                    nombre=proveedor_nombre, nit=numero_nit
                ),
                creado_por=usuario_id,
                es_administrativo=es_administrativo,
            )
        except ValueError as exc:
            raise SolicitudInvalidaError(str(exc)) from exc

        if rubro_id is not None and codigo_rubro is not None:
            gasto.asignar_imputacion(
                Imputacion(
                    convenio_id=convenio_id, rubro_codigo=codigo_rubro
                ),
                rubro_id=rubro_id,
            )
        gasto.adjuntar_soporte(soporte)
        await self._gastos.guardar(gasto)
        return gasto
