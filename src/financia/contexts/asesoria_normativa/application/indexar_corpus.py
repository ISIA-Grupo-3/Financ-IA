"""Ingesta idempotente del corpus y versionado de DocumentoFuente (RF-10)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

import structlog

from financia.contexts.asesoria_normativa.application.ports import (
    DocumentoFuenteRepository,
    EmbeddingProvider,
)
from financia.contexts.asesoria_normativa.application.rag_errors import (
    EmbeddingError,
    VersionCorpusInvalidaError,
)
from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DIMENSIONES_EMBEDDING,
    DocumentoFuente,
    Fragmento,
)

logger = structlog.get_logger("financia.normativa.ingesta")


@dataclass(frozen=True, slots=True)
class ResultadoIngesta:
    """Resumen verificable de una corrida de ingesta."""

    documentos_nuevos: int
    documentos_omitidos: int
    fragmentos_indexados: int
    degradado: bool
    motivo_degradacion: str | None


class IndexarCorpus:
    """Indexa documentos por versión; nunca reescribe una versión publicada."""

    def __init__(
        self,
        *,
        repositorio: DocumentoFuenteRepository,
        embeddings: EmbeddingProvider,
    ) -> None:
        self._repositorio = repositorio
        self._embeddings = embeddings

    async def ejecutar(
        self, documentos: Sequence[DocumentoFuente]
    ) -> ResultadoIngesta:
        nuevos = 0
        omitidos = 0
        fragmentos_indexados = 0
        degradado = False
        motivo: str | None = None

        for documento in documentos:
            existente = await self._repositorio.obtener_por_titulo_version(
                documento.titulo, documento.version
            )
            if existente is not None:
                if existente.hash_sha256 == documento.hash_sha256:
                    omitidos += 1
                    continue
                raise VersionCorpusInvalidaError(
                    "INV-DOC-01: la versión "
                    f"{documento.version} de '{documento.titulo}' ya existe con "
                    "otro contenido; publique una versión nueva."
                )

            vectores, motivo_documento = await self._embeber(documento)
            if motivo_documento is not None:
                degradado = True
                motivo = motivo_documento
                logger.warning(
                    "ingesta_corpus_degradada",
                    documento=documento.titulo,
                    version=documento.version,
                    motivo=motivo_documento,
                )

            fragmentos = tuple(
                replace(fragmento, embedding=vector)
                for fragmento, vector in zip(
                    documento.fragmentos, vectores, strict=True
                )
            )
            await self._repositorio.guardar(
                replace(documento, fragmentos=fragmentos)
            )
            nuevos += 1
            fragmentos_indexados += len(fragmentos)

        logger.info(
            "ingesta_corpus",
            documentos_nuevos=nuevos,
            documentos_omitidos=omitidos,
            fragmentos_indexados=fragmentos_indexados,
            degradado=degradado,
        )
        return ResultadoIngesta(
            documentos_nuevos=nuevos,
            documentos_omitidos=omitidos,
            fragmentos_indexados=fragmentos_indexados,
            degradado=degradado,
            motivo_degradacion=motivo,
        )

    async def _embeber(
        self, documento: DocumentoFuente
    ) -> tuple[tuple[tuple[float, ...], ...], str | None]:
        """Devuelve un vector por Fragmento o vectores vacíos si degrada."""

        textos = [fragmento.contenido for fragmento in documento.fragmentos]
        try:
            vectores = await self._embeddings.embed(textos)
            if len(vectores) != len(textos):
                raise EmbeddingError(
                    "El proveedor devolvió una cantidad de embeddings "
                    "distinta de la de Fragmentos."
                )
            for vector in vectores:
                if len(vector) != DIMENSIONES_EMBEDDING:
                    raise EmbeddingError(
                        "El embedding no tiene "
                        f"{DIMENSIONES_EMBEDDING} dimensiones."
                    )
        except EmbeddingError as exc:
            vacios: tuple[tuple[float, ...], ...] = tuple(
                () for _ in documento.fragmentos
            )
            return vacios, type(exc).__name__ + ": " + str(exc)
        return tuple(tuple(vector) for vector in vectores), None


def fragmentos_sin_embedding(
    documento: DocumentoFuente,
) -> tuple[Fragmento, ...]:
    """Utilidad de pruebas: Fragmentos con embedding vacío."""

    return tuple(replace(fragmento, embedding=()) for fragmento in documento.fragmentos)
