"""Caché de extracciones por SHA-256 del archivo.

Evita gastar cuota cuando el mismo Soporte se procesa dos veces. La entrada
solo es válida si coinciden modelo, versión de prompt y hash del prompt; así un
cambio de prompt no devuelve resultados obsoletos.
"""

from __future__ import annotations

from pathlib import Path

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionCacheada,
    ExtraccionRealizada,
)


class ExtractionCache:
    """Caché en disco con un JSON por `sha256(contenido)`."""

    def __init__(self, directorio: str | Path) -> None:
        self._directorio = Path(directorio)
        self._directorio.mkdir(parents=True, exist_ok=True)

    def _ruta(self, archivo_sha256: str) -> Path:
        return self._directorio / f"{archivo_sha256}.json"

    def obtener(
        self,
        archivo_sha256: str,
        *,
        modelo: str,
        version_prompt: str,
        prompt_hash: str,
    ) -> ExtraccionRealizada | None:
        ruta = self._ruta(archivo_sha256)
        if not ruta.is_file():
            return None
        try:
            cacheada = ExtraccionCacheada.model_validate_json(
                ruta.read_text(encoding="utf-8")
            )
        except Exception:  # noqa: BLE001 - una caché corrupta se ignora
            return None
        if (
            cacheada.modelo != modelo
            or cacheada.version_prompt != version_prompt
            or cacheada.prompt_hash != prompt_hash
        ):
            return None
        return ExtraccionRealizada(
            datos=cacheada.datos,
            modelo=cacheada.modelo,
            version_prompt=cacheada.version_prompt,
            prompt_hash=cacheada.prompt_hash,
            tokens_entrada=cacheada.tokens_entrada,
            tokens_salida=cacheada.tokens_salida,
            desde_cache=True,
            latencia_ms=0.0,
            archivo_sha256=archivo_sha256,
        )

    def guardar(self, extraccion: ExtraccionRealizada) -> None:
        if not extraccion.archivo_sha256:
            return
        cacheada = ExtraccionCacheada(
            datos=extraccion.datos,
            modelo=extraccion.modelo,
            version_prompt=extraccion.version_prompt,
            prompt_hash=extraccion.prompt_hash,
            tokens_entrada=extraccion.tokens_entrada,
            tokens_salida=extraccion.tokens_salida,
            archivo_sha256=extraccion.archivo_sha256,
        )
        self._ruta(extraccion.archivo_sha256).write_text(
            cacheada.model_dump_json(indent=2),
            encoding="utf-8",
        )
