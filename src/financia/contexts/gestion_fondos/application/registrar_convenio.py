"""Caso de uso: registrar un Convenio con Rubros y topes (RF-02)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from financia.contexts.gestion_fondos.application.ports import (
    ConvenioRepository,
    DonanteRepository,
)
from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.dinero import Dinero
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.shared.domain.errors import (
    NoEncontradoError,
    SolicitudInvalidaError,
)
from financia.shared.domain.ids import nuevo_id


@dataclass(frozen=True, slots=True)
class RubroSolicitado:
    """Datos de entrada de un Rubro antes de construir el agregado."""

    codigo: str
    nombre: str
    tope: Decimal


class RegistrarConvenio:
    """Valida INV-CON-01 y persiste el Convenio con sus Rubros."""

    def __init__(
        self,
        convenios: ConvenioRepository,
        donantes: DonanteRepository,
    ) -> None:
        self._convenios = convenios
        self._donantes = donantes

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        usuario_id: UUID,
        donante_id: UUID,
        nombre: str,
        monto: Decimal,
        vigencia_inicio: date,
        vigencia_fin: date,
        porcentaje_administrativo: Decimal,
        rubros: list[RubroSolicitado],
    ) -> Convenio:
        donante = await self._donantes.obtener(organizacion_id, donante_id)
        if donante is None:
            raise NoEncontradoError("No existe el Donante en la organización.")

        convenio_id = nuevo_id()
        try:
            entidades = [
                Rubro(
                    id=nuevo_id(),
                    convenio_id=convenio_id,
                    codigo=rubro.codigo,
                    nombre=rubro.nombre,
                    tope=Dinero.desde(rubro.tope),
                )
                for rubro in rubros
            ]
            convenio = Convenio(
                id=convenio_id,
                organizacion_id=organizacion_id,
                donante_id=donante_id,
                nombre=nombre,
                monto=Dinero.desde(monto),
                vigencia=PeriodoVigencia(
                    inicio=vigencia_inicio, fin=vigencia_fin
                ),
                creado_por=usuario_id,
                porcentaje_administrativo=porcentaje_administrativo,
                rubros=entidades,
            )
        except ValueError as exc:
            raise SolicitudInvalidaError(str(exc)) from exc
        await self._convenios.guardar(convenio)
        return convenio
