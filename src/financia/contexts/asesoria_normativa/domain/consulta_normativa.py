"""Agregado `ConsultaNormativa` (AsesoriaNormativa).

INV-NOR-01: toda respuesta Fundamentada tiene al menos una Cita; si ningún
fragmento supera el umbral de relevancia de 0,75, la respuesta es
`SinFundamento` y no contiene conclusión normativa. Una vez emitida es
inmutable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from financia.contexts.asesoria_normativa.domain.cita import Cita
from financia.contexts.asesoria_normativa.domain.estado_respuesta import (
    EstadoRespuesta,
)
from financia.contexts.asesoria_normativa.domain.relevancia import (
    UMBRAL_RELEVANCIA,
    supera_umbral,
)
from financia.shared.domain.ids import ahora_utc, nuevo_id


@dataclass(frozen=True, slots=True)
class ConsultaNormativa:
    """Pregunta del usuario y respuesta fundamentada o sin fundamento."""

    id: UUID
    organizacion_id: UUID
    pregunta: str
    estado_respuesta: EstadoRespuesta
    modelo: str
    usuario_id: UUID | None = None
    respuesta: str | None = None
    umbral_relevancia: Decimal = UMBRAL_RELEVANCIA
    mejor_puntaje: Decimal | None = None
    citas: tuple[Cita, ...] = ()
    created_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if not self.pregunta.strip():
            raise ValueError("La Consulta normativa no puede estar vacía")
        if not self.modelo.strip():
            raise ValueError("La Consulta debe registrar el modelo usado")
        if Decimal(str(self.umbral_relevancia)) != UMBRAL_RELEVANCIA:
            raise ValueError("El umbral de relevancia debe ser exactamente 0,75")
        estado = EstadoRespuesta(self.estado_respuesta)
        object.__setattr__(self, "estado_respuesta", estado)

        if estado is EstadoRespuesta.FUNDAMENTADA:
            if not self.citas:
                raise ValueError(
                    "INV-NOR-01: una respuesta Fundamentada exige al menos una Cita"
                )
            if not supera_umbral(self.mejor_puntaje):
                raise ValueError(
                    "INV-NOR-01: la respuesta Fundamentada exige puntaje > 0,75"
                )
            if self.respuesta is None or not self.respuesta.strip():
                raise ValueError("Una respuesta Fundamentada debe tener contenido")
        else:
            if self.citas:
                raise ValueError(
                    "INV-NOR-01: una respuesta SinFundamento no puede citar "
                    "fragmentos por debajo del umbral"
                )
            if supera_umbral(self.mejor_puntaje):
                raise ValueError(
                    "INV-NOR-01: con puntaje > 0,75 la respuesta es Fundamentada"
                )

    @classmethod
    def emitir(
        cls,
        *,
        organizacion_id: UUID,
        pregunta: str,
        modelo: str,
        mejor_puntaje: Decimal | float | str | None,
        citas: list[Cita] | tuple[Cita, ...] = (),
        respuesta: str | None = None,
        usuario_id: UUID | None = None,
        consulta_id: UUID | None = None,
        creada_at: datetime | None = None,
    ) -> ConsultaNormativa:
        """Decide el estado aplicando el umbral estricto de INV-NOR-01."""

        citas_tuple = tuple(citas)
        if supera_umbral(mejor_puntaje):
            estado = EstadoRespuesta.FUNDAMENTADA
        else:
            estado = EstadoRespuesta.SIN_FUNDAMENTO
            citas_tuple = ()
            respuesta = None
        return cls(
            id=consulta_id or nuevo_id(),
            organizacion_id=organizacion_id,
            pregunta=pregunta,
            estado_respuesta=estado,
            modelo=modelo,
            usuario_id=usuario_id,
            respuesta=respuesta,
            mejor_puntaje=(
                Decimal(str(mejor_puntaje)) if mejor_puntaje is not None else None
            ),
            citas=citas_tuple,
            created_at=creada_at or ahora_utc(),
        )
