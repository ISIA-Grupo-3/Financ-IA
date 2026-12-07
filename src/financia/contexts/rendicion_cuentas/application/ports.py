"""Puertos de RendicionCuentas.

No importa `domain` ni `application` de otros contextos (E2-03): la raíz de
composición adapta GestionFondos y EjecucionGastos a estos contratos.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.contexts.rendicion_cuentas.domain.informe_ejecucion import (
    InformeEjecucion,
)
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.shared.domain.nit import NIT


@dataclass(frozen=True, slots=True)
class LineaFuente:
    """Snapshot de un Gasto Confirmado que entra al Informe."""

    gasto_id: UUID
    rubro_id: UUID
    fecha_soporte: date
    valor: Dinero
    proveedor_nombre: str
    proveedor_nit: NIT
    soporte_id: UUID
    soporte_nombre_archivo: str
    soporte_hash_sha256: str
    es_administrativo: bool = False


@dataclass(frozen=True, slots=True)
class SaldoFuente:
    """Saldo de un Rubro calculado a la Fecha de corte."""

    rubro_id: UUID
    codigo: str
    nombre: str
    tope: Dinero
    ejecutado_hasta_corte: Dinero
    saldo_disponible: Dinero


@dataclass(frozen=True, slots=True)
class DatosInforme:
    convenio_id: UUID
    convenio_nombre: str
    esal_nombre: str
    donante_nombre: str
    donante_nit: NIT
    convenio_monto: Dinero
    porcentaje_administrativo: Decimal
    ejecutado_administrativo: Dinero
    lineas: tuple[LineaFuente, ...]
    saldos: tuple[SaldoFuente, ...]


@dataclass(frozen=True, slots=True)
class ResultadoInforme:
    informe: InformeEjecucion
    saldos: tuple[SaldoFuente, ...]
    creado: bool = True


class FuenteInformePort(Protocol):
    async def obtener(
        self,
        organizacion_id: UUID,
        convenio_id: UUID,
        fecha_corte: date,
    ) -> DatosInforme | None: ...

    async def saldos(
        self,
        organizacion_id: UUID,
        convenio_id: UUID,
        lineas: tuple[LineaInforme, ...],
    ) -> tuple[SaldoFuente, ...]: ...

    async def nombre_convenio(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> str: ...


class PdfInformePort(Protocol):
    def generar(
        self,
        *,
        informe_id: UUID,
        organizacion_id: UUID,
        convenio_id: UUID,
        convenio_nombre: str,
        esal_nombre: str,
        donante_nombre: str,
        donante_nit: NIT,
        convenio_monto: Dinero,
        porcentaje_administrativo: Decimal,
        ejecutado_administrativo: Dinero,
        fecha_corte: date,
        emitido_at: datetime,
        hash_contenido: str,
        lineas: tuple[LineaInforme, ...],
        saldos: tuple[SaldoFuente, ...],
        total: Dinero,
    ) -> bytes: ...


class InformeRepository(Protocol):
    async def guardar(self, informe: InformeEjecucion) -> None: ...

    async def obtener(
        self, organizacion_id: UUID, informe_id: UUID
    ) -> InformeEjecucion | None: ...

    async def buscar_por_convenio_fecha(
        self, organizacion_id: UUID, convenio_id: UUID, fecha_corte: date
    ) -> InformeEjecucion | None: ...

    async def listar(
        self, organizacion_id: UUID, convenio_id: UUID | None = None
    ) -> list[InformeEjecucion]: ...
