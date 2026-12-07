"""Adaptadores de embeddings de AsesoriaNormativa.

`GeminiEmbeddingAdapter` llama a Google AI Studio con el modelo configurado en
`EMBEDDING_MODEL` y dimensión explícita `EMBEDDING_DIMENSIONS` (768, la columna
`normativa.fragmentos.embedding`). `SimulatedEmbeddingAdapter` no inventa
vectores: falla de forma controlada para forzar la búsqueda léxica registrada.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from financia.contexts.asesoria_normativa.application.rag_errors import (
    EmbeddingError,
)


class GeminiEmbeddingAdapter:
    """Embeddings reales de Google AI Studio detrás de `EmbeddingProvider`."""

    proveedor = "gemini"

    def __init__(
        self,
        *,
        api_key: str | None,
        modelo: str,
        dimensiones: int = 768,
        timeout_segundos: float = 12.0,
        cliente: Any | None = None,
    ) -> None:
        if dimensiones <= 0:
            raise ValueError("La dimensión del embedding debe ser positiva")
        self.modelo = modelo
        self.dimensiones = dimensiones
        self._api_key = api_key
        self._timeout_segundos = timeout_segundos
        self._cliente = cliente

    def _obtener_cliente(self) -> Any:
        if self._cliente is not None:
            return self._cliente
        if not self._api_key:
            raise EmbeddingError(
                "GEMINI_API_KEY no está configurada; se usará búsqueda léxica."
            )
        try:
            from google import genai
            from google.genai import types

            self._cliente = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(
                    timeout=int(self._timeout_segundos * 1000)
                ),
            )
        except Exception as exc:  # noqa: BLE001 - se traduce al puerto
            raise EmbeddingError(
                "No fue posible inicializar el cliente de embeddings."
            ) from exc
        return self._cliente

    async def embed(self, textos: Sequence[str]) -> list[tuple[float, ...]]:
        if not textos:
            return []
        from google.genai import types

        cliente = self._obtener_cliente()
        try:
            respuesta = await cliente.aio.models.embed_content(
                model=self.modelo,
                contents=list(textos),
                config=types.EmbedContentConfig(
                    output_dimensionality=self.dimensiones
                ),
            )
        except Exception as exc:  # noqa: BLE001 - red, cuota o modelo inválido
            raise EmbeddingError(
                f"El proveedor de embeddings no respondió ({type(exc).__name__})."
            ) from exc

        embeddings = getattr(respuesta, "embeddings", None)
        if not embeddings or len(embeddings) != len(textos):
            raise EmbeddingError(
                "El proveedor devolvió una cantidad de embeddings inesperada."
            )
        vectores: list[tuple[float, ...]] = []
        for embedding in embeddings:
            valores = getattr(embedding, "values", None)
            if valores is None or len(valores) != self.dimensiones:
                raise EmbeddingError(
                    "El embedding no tiene la dimensión configurada "
                    f"({self.dimensiones})."
                )
            vectores.append(tuple(float(valor) for valor in valores))
        return vectores


class SimulatedEmbeddingAdapter:
    """Modo sin red: no genera vectores y obliga a la degradación léxica."""

    proveedor = "simulated"

    def __init__(self, *, modelo: str, dimensiones: int = 768) -> None:
        self.modelo = modelo
        self.dimensiones = dimensiones

    async def embed(self, textos: Sequence[str]) -> list[tuple[float, ...]]:
        raise EmbeddingError(
            "EMBEDDING_MODE=simulated: recuperación léxica deliberada."
        )
