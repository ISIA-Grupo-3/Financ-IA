"""Agregado `PropuestaExtraccion` (AsistenciaIA).

INV-PRO-01: es inmutable una vez emitida; guarda el modelo y la versión del
prompt usados. No tiene efecto hasta la confirmación humana. `saldo_resultante`
es informativo y no descuenta nada.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from financia.contexts.asistencia_ia.domain.campo_extraido import CampoExtraido
from financia.contexts.asistencia_ia.domain.dinero import Dinero
from financia.shared.domain.ids import ahora_utc, nuevo_id


@dataclass(frozen=True, slots=True)
class PropuestaExtraccion:
    """Sugerencia del agente con Confianza por campo; nunca confirma."""

    id: UUID
    organizacion_id: UUID
    gasto_id: UUID
    modelo: str
    version_prompt: str
    campos: tuple[CampoExtraido, ...]
    convenio_propuesto_id: UUID | None = None
    rubro_propuesto_id: UUID | None = None
    saldo_resultante: Dinero | None = None
    emitida_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if not self.modelo.strip():
            raise ValueError("La Propuesta debe registrar el modelo usado")
        if not self.version_prompt.strip():
            raise ValueError("La Propuesta debe registrar la versión del prompt")
        if not self.campos:
            raise ValueError("La Propuesta debe tener al menos un CampoExtraido")
        nombres = [campo.campo for campo in self.campos]
        if len(nombres) != len(set(nombres)):
            raise ValueError("Cada campo se extrae una sola vez")

    @classmethod
    def emitir(
        cls,
        *,
        organizacion_id: UUID,
        gasto_id: UUID,
        modelo: str,
        version_prompt: str,
        campos: list[CampoExtraido] | tuple[CampoExtraido, ...],
        convenio_propuesto_id: UUID | None = None,
        rubro_propuesto_id: UUID | None = None,
        saldo_resultante: Dinero | None = None,
        emitida_at: datetime | None = None,
        propuesta_id: UUID | None = None,
    ) -> PropuestaExtraccion:
        return cls(
            id=propuesta_id or nuevo_id(),
            organizacion_id=organizacion_id,
            gasto_id=gasto_id,
            modelo=modelo,
            version_prompt=version_prompt,
            campos=tuple(campos),
            convenio_propuesto_id=convenio_propuesto_id,
            rubro_propuesto_id=rubro_propuesto_id,
            saldo_resultante=saldo_resultante,
            emitida_at=emitida_at or ahora_utc(),
        )

    def campo(self, nombre: str) -> CampoExtraido:
        for extraido in self.campos:
            if extraido.campo == nombre:
                return extraido
        raise ValueError(f"La Propuesta no contiene el campo {nombre!r}")
