"""Flujo del agente de asistencia: máquina de estados explícita (C8).

Decisión de diseño: se usa una máquina de estados explícita y no LangGraph.
El flujo tiene cinco pasos finitos y auditables —leer Soporte, extraer,
proponer imputación, verificar Saldo y pedir Confirmación humana—; una tabla de
transiciones versionada en el código los hace testeables sin LLM ni red y
permite demostrar que el agente nunca confirma ni escribe en la base de datos.
LangGraph habría añadido un grafo, un runtime y estado persistente que este
prototipo no necesita; la consecuencia para el informe es que el E1 dibujó un
agente LangGraph y el E2 construyó esta máquina de estados (ver AD-07).

La clase no importa adaptadores de infraestructura: recibe los puertos. La
Confirmación es humana y ocurre fuera de este flujo (constitución III).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID

from financia.contexts.asistencia_ia.application.extraer_soporte import (
    ExtraerSoporte,
)
from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    ResultadoPropuesta,
)
from financia.contexts.asistencia_ia.application.ports import (
    GastoPropuestaPort,
    SaldoRubro,
    SaldoRubroPort,
)
from financia.contexts.asistencia_ia.application.proponer_imputacion import (
    ProponerImputacion,
)
from financia.shared.domain.errors import (
    GastoConfirmadoInmutableError,
    LlmNoDisponibleError,
    NoEncontradoError,
    SoporteInvalidoError,
)
from financia.shared.domain.ids import nuevo_id


class PasoFlujo(StrEnum):
    LEER_SOPORTE = "leer_soporte"
    EXTRAER = "extraer"
    PROPONER_IMPUTACION = "proponer_imputacion"
    VERIFICAR_SALDO = "verificar_saldo"
    PEDIR_CONFIRMACION_HUMANA = "pedir_confirmacion_humana"


class EstadoFlujo(StrEnum):
    INICIADO = "Iniciado"
    SOPORTE_LEIDO = "SoporteLeido"
    EXTRAIDO = "Extraido"
    IMPUTACION_PROPUESTA = "ImputacionPropuesta"
    SALDO_VERIFICADO = "SaldoVerificado"
    ESPERANDO_CONFIRMACION_HUMANA = "EsperandoConfirmacionHumana"
    BLOQUEADO = "Bloqueado"
    DEGRADADO = "Degradado"


class EstadoPaso(StrEnum):
    COMPLETADO = "Completado"
    FALLIDO = "Fallido"


@dataclass(frozen=True, slots=True)
class PasoEjecutado:
    paso: PasoFlujo
    estado: EstadoPaso
    detalle: str | None = None


@dataclass(frozen=True, slots=True)
class ResultadoFlujo:
    flujo_id: UUID
    gasto_id: UUID
    estado: EstadoFlujo
    pasos: tuple[PasoEjecutado, ...]
    propuesta: ResultadoPropuesta | None = None
    saldo: SaldoRubro | None = None
    requiere_confirmacion_humana: bool = False
    codigo: str | None = None
    mensaje: str | None = None


# Tabla explícita: (estado actual, paso, éxito) -> estado siguiente.
_TRANSICIONES: dict[tuple[EstadoFlujo, PasoFlujo, bool], EstadoFlujo] = {
    (EstadoFlujo.INICIADO, PasoFlujo.LEER_SOPORTE, True): (
        EstadoFlujo.SOPORTE_LEIDO
    ),
    (EstadoFlujo.SOPORTE_LEIDO, PasoFlujo.EXTRAER, True): (
        EstadoFlujo.EXTRAIDO
    ),
    (EstadoFlujo.SOPORTE_LEIDO, PasoFlujo.EXTRAER, False): (
        EstadoFlujo.DEGRADADO
    ),
    (EstadoFlujo.EXTRAIDO, PasoFlujo.PROPONER_IMPUTACION, True): (
        EstadoFlujo.IMPUTACION_PROPUESTA
    ),
    (EstadoFlujo.IMPUTACION_PROPUESTA, PasoFlujo.VERIFICAR_SALDO, True): (
        EstadoFlujo.SALDO_VERIFICADO
    ),
    (
        EstadoFlujo.SALDO_VERIFICADO,
        PasoFlujo.PEDIR_CONFIRMACION_HUMANA,
        True,
    ): EstadoFlujo.ESPERANDO_CONFIRMACION_HUMANA,
    (
        EstadoFlujo.SALDO_VERIFICADO,
        PasoFlujo.PEDIR_CONFIRMACION_HUMANA,
        False,
    ): EstadoFlujo.BLOQUEADO,
}


@dataclass
class _Sesion:
    estado: EstadoFlujo = EstadoFlujo.INICIADO
    pasos: list[PasoEjecutado] = field(default_factory=list)

    def transitar(
        self, paso: PasoFlujo, *, exito: bool, detalle: str | None = None
    ) -> None:
        clave = (self.estado, paso, exito)
        siguiente = _TRANSICIONES.get(clave)
        if siguiente is None:
            raise RuntimeError(
                f"Transición no permitida: {self.estado} + {paso} "
                f"(exito={exito})"
            )
        self.estado = siguiente
        self.pasos.append(
            PasoEjecutado(
                paso=paso,
                estado=(
                    EstadoPaso.COMPLETADO if exito else EstadoPaso.FALLIDO
                ),
                detalle=detalle,
            )
        )


class FlujoAsistente:
    """Orquesta los cinco pasos; no confirma ni persiste efectos contables."""

    def __init__(
        self,
        *,
        gastos: GastoPropuestaPort,
        extraer: ExtraerSoporte,
        proponer: ProponerImputacion,
        saldos: SaldoRubroPort,
    ) -> None:
        self._gastos = gastos
        self._extraer = extraer
        self._proponer = proponer
        self._saldos = saldos

    async def ejecutar(
        self, *, organizacion_id: UUID, gasto_id: UUID
    ) -> ResultadoFlujo:
        sesion = _Sesion()
        flujo_id = nuevo_id()

        gasto = await self._gastos.obtener(organizacion_id, gasto_id)
        if gasto is None:
            raise NoEncontradoError("No existe el Gasto solicitado.")
        if gasto.estado != "Propuesto":
            raise GastoConfirmadoInmutableError(
                "Solo se ejecuta el flujo sobre un Gasto Propuesto; un Gasto "
                "Confirmado o Anulado es inmutable (INV-GAS-02)."
            )
        if gasto.soporte is None:
            raise SoporteInvalidoError(
                "El Gasto no tiene Soporte para leer."
            )
        sesion.transitar(PasoFlujo.LEER_SOPORTE, exito=True)

        try:
            extraccion: ExtraccionRealizada = await self._extraer.ejecutar(
                gasto.soporte
            )
        except LlmNoDisponibleError as exc:
            sesion.transitar(
                PasoFlujo.EXTRAER,
                exito=False,
                detalle="Proveedor LLM no disponible; registro manual.",
            )
            return ResultadoFlujo(
                flujo_id=flujo_id,
                gasto_id=gasto_id,
                estado=sesion.estado,
                pasos=tuple(sesion.pasos),
                codigo="LLM_NO_DISPONIBLE",
                mensaje=str(exc),
            )
        sesion.transitar(PasoFlujo.EXTRAER, exito=True)

        propuesta = await self._proponer.ejecutar(
            organizacion_id=organizacion_id,
            gasto_id=gasto_id,
            extraccion=extraccion,
        )
        sesion.transitar(PasoFlujo.PROPONER_IMPUTACION, exito=True)

        if propuesta.convenio_id is None or propuesta.rubro_id is None:
            sesion.transitar(
                PasoFlujo.VERIFICAR_SALDO,
                exito=False,
                detalle="La propuesta no tiene Convenio y Rubro.",
            )
            return ResultadoFlujo(
                flujo_id=flujo_id,
                gasto_id=gasto_id,
                estado=sesion.estado,
                pasos=tuple(sesion.pasos),
                propuesta=propuesta,
                codigo="SOLICITUD_INVALIDA",
                mensaje="La propuesta no tiene Convenio y Rubro.",
            )

        saldo = await self._saldos.obtener(
            organizacion_id, propuesta.convenio_id, propuesta.rubro_id
        )
        if saldo is None:
            raise NoEncontradoError(
                "No existe el Rubro propuesto en el Convenio."
            )
        sesion.transitar(PasoFlujo.VERIFICAR_SALDO, exito=True)

        if saldo.saldo_disponible < gasto.valor:
            sesion.transitar(
                PasoFlujo.PEDIR_CONFIRMACION_HUMANA,
                exito=False,
                detalle="El gasto dejaría el saldo del Rubro por debajo de cero.",
            )
            return ResultadoFlujo(
                flujo_id=flujo_id,
                gasto_id=gasto_id,
                estado=sesion.estado,
                pasos=tuple(sesion.pasos),
                propuesta=propuesta,
                saldo=saldo,
                requiere_confirmacion_humana=False,
                codigo="SOBRE_EJECUCION",
                mensaje=(
                    "El Saldo disponible no cubre el Gasto; la Confirmación "
                    "humana sería rechazada (INV-CON-02)."
                ),
            )

        sesion.transitar(PasoFlujo.PEDIR_CONFIRMACION_HUMANA, exito=True)
        return ResultadoFlujo(
            flujo_id=flujo_id,
            gasto_id=gasto_id,
            estado=sesion.estado,
            pasos=tuple(sesion.pasos),
            propuesta=propuesta,
            saldo=saldo,
            requiere_confirmacion_humana=True,
            mensaje=(
                "Propuesta lista. La Confirmación es humana y se realiza en "
                "POST /api/v1/gastos/{gastoId}/confirmacion."
            ),
        )
