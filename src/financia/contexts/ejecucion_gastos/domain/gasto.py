"""Agregado `Gasto` (EjecucionGastos).

Invariantes de `docs/specs/sdd/domain-model.yaml`:

- **INV-GAS-01**: un Gasto Confirmado exige Soporte e Imputación; la fecha del
  Soporte está dentro de la vigencia del Convenio (esta última se valida con
  `Convenio.validar_fecha_soporte` en el caso de uso).
- **INV-GAS-02**: un gasto confirmado solo se anula (con motivo), nunca se
  edita; la anulación libera saldo (el evento `GastoAnulado` devuelve el valor
  al Rubro).

El estado `Confirmado` es inmutable: toda corrección antes de confirmar pasa
por `actualizar`, y cualquier intento posterior lanza
`GASTO_CONFIRMADO_INMUTABLE`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.domain.estado_gasto import EstadoGasto
from financia.contexts.ejecucion_gastos.domain.events import (
    GastoAnulado,
    GastoConfirmado,
)
from financia.contexts.ejecucion_gastos.domain.imputacion import Imputacion
from financia.contexts.ejecucion_gastos.domain.soporte import (
    DocumentoSoporte,
    Proveedor,
)
from financia.shared.domain.errors import (
    GastoConfirmadoInmutableError,
    SolicitudInvalidaError,
    SoporteInvalidoError,
)
from financia.shared.domain.ids import ahora_utc


@dataclass(slots=True)
class Gasto:
    """Salida de recursos respaldada por un Soporte e imputada a un Rubro."""

    id: UUID
    organizacion_id: UUID
    convenio_id: UUID
    valor: Dinero
    fecha_soporte: date
    proveedor: Proveedor
    creado_por: UUID
    es_administrativo: bool = False
    rubro_id: UUID | None = None
    propuesta_id: UUID | None = None
    soporte: DocumentoSoporte | None = None
    imputacion: Imputacion | None = None
    estado: EstadoGasto = EstadoGasto.PROPUESTO
    motivo_anulacion: str | None = None
    confirmado_at: datetime | None = None
    confirmado_por: UUID | None = None
    anulado_at: datetime | None = None
    anulado_por: UUID | None = None
    creado_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        self.estado = EstadoGasto(self.estado)
        if type(self.fecha_soporte) is not date:
            raise ValueError("La fecha del Soporte debe ser una fecha de negocio")
        if self.estado is EstadoGasto.PROPUESTO:
            if any(
                valor is not None
                for valor in (
                    self.motivo_anulacion,
                    self.confirmado_at,
                    self.confirmado_por,
                    self.anulado_at,
                    self.anulado_por,
                )
            ):
                raise ValueError("Un Gasto Propuesto no puede tener marcas de cierre")

    @property
    def esta_confirmado(self) -> bool:
        return self.estado is EstadoGasto.CONFIRMADO

    @property
    def esta_anulado(self) -> bool:
        return self.estado is EstadoGasto.ANULADO

    def _exigir_propuesto(self) -> None:
        if self.estado is not EstadoGasto.PROPUESTO:
            raise GastoConfirmadoInmutableError(
                "Un Gasto Confirmado o Anulado no se puede editar "
                "(INV-GAS-02)"
            )

    def actualizar(
        self,
        *,
        convenio_id: UUID | None = None,
        valor: Dinero | None = None,
        fecha_soporte: date | None = None,
        proveedor: Proveedor | None = None,
        es_administrativo: bool | None = None,
    ) -> None:
        """Corrige un Gasto Propuesto; un Confirmado es inmutable.

        ``convenio_id`` permite aceptar la corrección de Convenio que RF-06
        admite antes de la Confirmación; la Imputación se asigna después con
        ``asignar_imputacion``.
        """

        self._exigir_propuesto()
        if convenio_id is not None:
            self.convenio_id = convenio_id
        if valor is not None:
            self.valor = valor
        if fecha_soporte is not None:
            if type(fecha_soporte) is not date:
                raise ValueError("La fecha del Soporte debe ser una fecha de negocio")
            self.fecha_soporte = fecha_soporte
        if proveedor is not None:
            self.proveedor = proveedor
        if es_administrativo is not None:
            self.es_administrativo = es_administrativo

    def asignar_imputacion(
        self, imputacion: Imputacion, *, rubro_id: UUID | None = None
    ) -> None:
        """Asigna Convenio y Rubro; `rubro_id` es la referencia física."""

        self._exigir_propuesto()
        if imputacion.convenio_id != self.convenio_id:
            raise ValueError("La Imputación pertenece a otro Convenio")
        self.imputacion = imputacion
        if rubro_id is not None:
            self.rubro_id = rubro_id

    def adjuntar_soporte(self, soporte: DocumentoSoporte) -> None:
        self._exigir_propuesto()
        self.soporte = soporte

    def confirmar(
        self, confirmado_por: UUID, *, ahora: datetime | None = None
    ) -> GastoConfirmado:
        """INV-GAS-01: exige Soporte e Imputación y congela el Gasto."""

        self._exigir_propuesto()
        if self.soporte is None:
            raise SoporteInvalidoError(
                "No se puede confirmar un Gasto sin Soporte (INV-GAS-01)"
            )
        if self.imputacion is None:
            raise SolicitudInvalidaError(
                "No se puede confirmar un Gasto sin Imputación (INV-GAS-01)"
            )
        momento = ahora or ahora_utc()
        self.estado = EstadoGasto.CONFIRMADO
        self.confirmado_at = momento
        self.confirmado_por = confirmado_por
        return GastoConfirmado.crear(
            gasto_id=self.id,
            organizacion_id=self.organizacion_id,
            convenio_id=self.convenio_id,
            rubro_id=self.rubro_id,
            rubro_codigo=self.imputacion.rubro_codigo,
            valor=str(self.valor),
            fecha_soporte=self.fecha_soporte,
            es_administrativo=self.es_administrativo,
            confirmado_por=confirmado_por,
            ocurrido_at=momento,
        )

    def anular(
        self,
        motivo: str,
        anulado_por: UUID,
        *,
        ahora: datetime | None = None,
    ) -> GastoAnulado:
        """INV-GAS-02: anula con motivo y emite la liberación de saldo."""

        if not motivo.strip():
            raise ValueError("La anulación exige un motivo no vacío")
        if self.estado is EstadoGasto.ANULADO:
            raise GastoConfirmadoInmutableError(
                "Un Gasto Anulado es terminal y no se puede volver a anular"
            )
        if self.estado is not EstadoGasto.CONFIRMADO:
            raise ValueError("Solo se anula un Gasto Confirmado")
        if self.imputacion is None:
            raise SolicitudInvalidaError(
                "El Gasto Confirmado no tiene Imputación registrada"
            )
        momento = ahora or ahora_utc()
        self.estado = EstadoGasto.ANULADO
        self.motivo_anulacion = motivo.strip()
        self.anulado_at = momento
        self.anulado_por = anulado_por
        return GastoAnulado(
            gasto_id=self.id,
            organizacion_id=self.organizacion_id,
            convenio_id=self.convenio_id,
            rubro_id=self.rubro_id,
            rubro_codigo=self.imputacion.rubro_codigo,
            valor=str(self.valor),
            es_administrativo=self.es_administrativo,
            motivo=self.motivo_anulacion,
            anulado_por=anulado_por,
            ocurrido_at=momento,
        )

    def __str__(self) -> str:
        return f"Gasto({self.id}, {self.valor}, {self.estado.value})"
