"""Entidad `Rubro` interna del agregado Convenio.

INV-CON-02: lo ejecutado por rubro es menor o igual al tope del rubro; toda
sobre-ejecución se rechaza con `SOBRE_EJECUCION`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from financia.contexts.gestion_fondos.domain.dinero import Dinero
from financia.shared.domain.errors import SobreEjecucionError


@dataclass(slots=True)
class Rubro:
    """Línea presupuestal de un Convenio con su tope y lo ejecutado."""

    id: UUID
    convenio_id: UUID
    codigo: str
    nombre: str
    tope: Dinero
    ejecutado: Dinero = field(default_factory=Dinero.cero)

    def __post_init__(self) -> None:
        if not self.codigo.strip():
            raise ValueError("El código del Rubro no puede estar vacío")
        if not self.nombre.strip():
            raise ValueError("El nombre del Rubro no puede estar vacío")
        if self.ejecutado > self.tope:
            raise SobreEjecucionError(
                f"El Rubro {self.codigo} ya ejecutó más que su tope"
            )

    @property
    def saldo_disponible(self) -> Dinero:
        """Tope del Rubro menos lo ejecutado (glosario: Saldo disponible)."""

        return self.tope.restar(self.ejecutado)

    def validar_ejecucion(self, valor: Dinero) -> None:
        """INV-CON-02 sin mutar: la suma no puede superar el tope."""

        if self.ejecutado.sumar(valor) > self.tope:
            disponible = self.saldo_disponible
            raise SobreEjecucionError(
                f"El Rubro {self.codigo} solo tiene {disponible} disponible; "
                f"se intentó ejecutar {valor}"
            )

    def registrar_ejecucion(self, valor: Dinero) -> None:
        self.validar_ejecucion(valor)
        self.ejecutado = self.ejecutado.sumar(valor)

    def liberar(self, valor: Dinero) -> None:
        """Devuelve saldo al Rubro; usado por la anulación (INV-GAS-02)."""

        if valor > self.ejecutado:
            raise ValueError(
                f"No se puede liberar {valor} del Rubro {self.codigo}: "
                f"solo hay {self.ejecutado} ejecutado"
            )
        self.ejecutado = self.ejecutado.restar(valor)
