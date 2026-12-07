"""Agregado `DocumentoFuente` con sus `Fragmento` (AsesoriaNormativa).

INV-DOC-01: un Fragmento pertenece a una sola versión del documento; las citas
conservan la versión del corpus que las originó. Cada versión es inmutable.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from financia.shared.domain.ids import ahora_utc, nuevo_id

DIMENSIONES_EMBEDDING = 768
_HASH = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class Fragmento:
    """Unidad de recuperación del RAG, ligada a una versión del documento."""

    id: UUID
    documento_fuente_id: UUID
    orden: int
    contenido: str
    embedding: tuple[float, ...] = ()
    articulo: str | None = None
    seccion: str | None = None

    def __post_init__(self) -> None:
        if self.orden < 1:
            raise ValueError("El orden del Fragmento debe ser ≥ 1")
        if not self.contenido.strip():
            raise ValueError("El Fragmento no puede estar vacío")
        if self.embedding and len(self.embedding) != DIMENSIONES_EMBEDDING:
            raise ValueError(
                f"El embedding debe tener {DIMENSIONES_EMBEDDING} dimensiones"
            )


@dataclass(frozen=True, slots=True)
class DocumentoFuente:
    """Versión de un documento del corpus normativo."""

    id: UUID
    titulo: str
    tipo_fuente: str
    version: int
    vigente_desde: date
    hash_sha256: str
    fragmentos: tuple[Fragmento, ...] = ()
    created_at: datetime = field(default_factory=ahora_utc)

    def __post_init__(self) -> None:
        if not self.titulo.strip():
            raise ValueError("El título del DocumentoFuente no puede estar vacío")
        if not self.tipo_fuente.strip():
            raise ValueError("El tipo de fuente no puede estar vacío")
        if self.version < 1:
            raise ValueError("La versión del DocumentoFuente debe ser ≥ 1")
        if not _HASH.match(self.hash_sha256):
            raise ValueError("El hash SHA-256 del documento no es válido")
        for fragmento in self.fragmentos:
            if fragmento.documento_fuente_id != self.id:
                raise ValueError(
                    "INV-DOC-01: el Fragmento pertenece a otra versión del documento"
                )
        ordenes = [fragmento.orden for fragmento in self.fragmentos]
        if len(ordenes) != len(set(ordenes)):
            raise ValueError("El orden de los Fragmentos debe ser único")

    @classmethod
    def crear(
        cls,
        *,
        titulo: str,
        tipo_fuente: str,
        version: int,
        vigente_desde: date,
        hash_sha256: str,
        fragmentos: list[Fragmento] | tuple[Fragmento, ...] = (),
        documento_id: UUID | None = None,
    ) -> DocumentoFuente:
        identificador = documento_id or nuevo_id()
        fragmentos_ligados = tuple(
            Fragmento(
                id=fragmento.id,
                documento_fuente_id=identificador,
                orden=fragmento.orden,
                contenido=fragmento.contenido,
                embedding=fragmento.embedding,
                articulo=fragmento.articulo,
                seccion=fragmento.seccion,
            )
            for fragmento in fragmentos
        )
        return cls(
            id=identificador,
            titulo=titulo,
            tipo_fuente=tipo_fuente,
            version=version,
            vigente_desde=vigente_desde,
            hash_sha256=hash_sha256,
            fragmentos=fragmentos_ligados,
        )
