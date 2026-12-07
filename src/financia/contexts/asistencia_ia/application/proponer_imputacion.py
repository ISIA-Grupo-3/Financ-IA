"""Caso de uso: proponer Convenio y Rubro con Saldo resultante (RF-05).

La propuesta es inmutable y no tiene efecto contable: no toca `rubros.ejecutado`
ni confirma el Gasto (INV-PRO-01, INV-GAS-02). La selección del Rubro es
determinista: se respeta el Rubro ya indicado en el Gasto; si no existe, se
elige el primer Rubro, por código, con Saldo disponible suficiente; si ninguno
alcanza, se propone el de mayor saldo sin afirmar un saldo resultante.
"""

from __future__ import annotations

from uuid import UUID

from financia.contexts.asistencia_ia.application.extraer_soporte import (
    ExtraerSoporte,
)
from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    ResultadoPropuesta,
)
from financia.contexts.asistencia_ia.application.ports import (
    ConvenioPropuesta,
    ConvenioPropuestaPort,
    GastoPropuestaPort,
    PropuestaRepository,
    RubroPropuesta,
)
from financia.contexts.asistencia_ia.domain.campo_extraido import CampoExtraido
from financia.contexts.asistencia_ia.domain.confianza import Confianza
from financia.contexts.asistencia_ia.domain.dinero import Dinero
from financia.contexts.asistencia_ia.domain.propuesta_extraccion import (
    PropuestaExtraccion,
)
from financia.shared.domain.errors import (
    GastoConfirmadoInmutableError,
    NoEncontradoError,
    SolicitudInvalidaError,
    SoporteInvalidoError,
)


class ProponerImputacion:
    """Orquesta extracción, selección de Rubro y emisión de la Propuesta."""

    def __init__(
        self,
        *,
        extraer: ExtraerSoporte,
        gastos: GastoPropuestaPort,
        convenios: ConvenioPropuestaPort,
        propuestas: PropuestaRepository,
    ) -> None:
        self._extraer = extraer
        self._gastos = gastos
        self._convenios = convenios
        self._propuestas = propuestas

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        gasto_id: UUID,
        extraccion: ExtraccionRealizada | None = None,
    ) -> ResultadoPropuesta:
        gasto = await self._gastos.obtener(organizacion_id, gasto_id)
        if gasto is None:
            raise NoEncontradoError("No existe el Gasto solicitado.")
        if gasto.estado != "Propuesto":
            raise GastoConfirmadoInmutableError(
                "Solo se propone imputación para un Gasto Propuesto; "
                "un Gasto Confirmado o Anulado es inmutable (INV-GAS-02)."
            )

        convenio = await self._convenios.obtener(
            organizacion_id, gasto.convenio_id
        )
        if convenio is None:
            raise NoEncontradoError("No existe el Convenio del Gasto.")
        if not convenio.rubros:
            raise SolicitudInvalidaError(
                "El Convenio no tiene Rubros para proponer."
            )

        if gasto.propuesta_id is not None:
            existente = await self._propuestas.obtener(
                organizacion_id, gasto.propuesta_id
            )
            if existente is not None:
                rubro = convenio.rubro(existente.rubro_propuesto_id)
                return self._resultado(existente, convenio, rubro, False)

        if gasto.soporte is None:
            raise SoporteInvalidoError(
                "El Gasto no tiene Soporte para extraer."
            )

        if extraccion is None:
            extraccion = await self._extraer.ejecutar(gasto.soporte)
        datos = extraccion.datos
        valor = Dinero(datos.valor.valor)
        rubro = self._seleccionar_rubro(convenio.rubros, gasto.rubro_id, valor)
        saldo_resultante = (
            rubro.saldo_disponible.restar(valor)
            if rubro.saldo_disponible >= valor
            else None
        )

        campos = (
            CampoExtraido(
                campo="proveedor",
                valor=datos.proveedor.valor,
                confianza=Confianza.desde(datos.proveedor.confianza),
            ),
            CampoExtraido(
                campo="nit",
                valor=datos.nit.valor,
                confianza=Confianza.desde(datos.nit.confianza),
            ),
            CampoExtraido(
                campo="fecha",
                valor=datos.fecha.valor,
                confianza=Confianza.desde(datos.fecha.confianza),
            ),
            CampoExtraido(
                campo="valor",
                valor=f"{datos.valor.valor:.2f}",
                confianza=Confianza.desde(datos.valor.confianza),
            ),
            CampoExtraido(
                campo="items",
                valor=[
                    {
                        "descripcion": item.descripcion,
                        "cantidad": (
                            f"{item.cantidad:.2f}"
                            if item.cantidad is not None
                            else None
                        ),
                        "valor": (
                            f"{item.valor:.2f}"
                            if item.valor is not None
                            else None
                        ),
                    }
                    for item in datos.items.valor
                ],
                confianza=Confianza.desde(datos.items.confianza),
            ),
        )
        propuesta = PropuestaExtraccion.emitir(
            organizacion_id=organizacion_id,
            gasto_id=gasto.id,
            modelo=extraccion.modelo,
            version_prompt=extraccion.version_prompt,
            campos=campos,
            convenio_propuesto_id=convenio.id,
            rubro_propuesto_id=rubro.id,
            saldo_resultante=saldo_resultante,
        )
        await self._propuestas.guardar(propuesta)
        await self._gastos.vincular_propuesta(
            organizacion_id, gasto.id, propuesta.id
        )
        return self._resultado(
            propuesta, convenio, rubro, extraccion.desde_cache
        )

    @staticmethod
    def _seleccionar_rubro(
        rubros: tuple[RubroPropuesta, ...],
        rubro_id: UUID | None,
        valor: Dinero,
    ) -> RubroPropuesta:
        if rubro_id is not None:
            elegido = next(
                (rubro for rubro in rubros if rubro.id == rubro_id), None
            )
            if elegido is not None:
                return elegido
        con_saldo = [rubro for rubro in rubros if rubro.saldo_disponible >= valor]
        if con_saldo:
            return con_saldo[0]
        return max(rubros, key=lambda rubro: rubro.saldo_disponible)

    @staticmethod
    def _resultado(
        propuesta: PropuestaExtraccion,
        convenio: ConvenioPropuesta,
        rubro: RubroPropuesta | None,
        desde_cache: bool,
    ) -> ResultadoPropuesta:
        saldo = propuesta.saldo_resultante
        return ResultadoPropuesta(
            propuesta_id=propuesta.id,
            gasto_id=propuesta.gasto_id,
            modelo=propuesta.modelo,
            version_prompt=propuesta.version_prompt,
            campos=propuesta.campos,
            convenio_id=propuesta.convenio_propuesto_id,
            convenio_nombre=convenio.nombre,
            rubro_id=propuesta.rubro_propuesto_id,
            rubro_codigo=rubro.codigo if rubro is not None else None,
            rubro_nombre=rubro.nombre if rubro is not None else None,
            saldo_resultante=(
                saldo.como_decimal() if saldo is not None else None
            ),
            desde_cache=desde_cache,
            emitida_at=propuesta.emitida_at,
        )
