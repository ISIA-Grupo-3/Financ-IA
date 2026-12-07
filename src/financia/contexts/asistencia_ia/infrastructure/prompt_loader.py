"""Carga y versiona el prompt de extracción.

El prompt es un artefacto versionado en `prompts/extract_v1.md`. Su SHA-256 se
calcula en tiempo de ejecución, se registra en cada llamada y acompaña la
trazabilidad de la Propuesta (INV-PRO-01: modelo y versión del prompt).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from financia.contexts.asistencia_ia.application.llm_contracts import (
    VERSION_PROMPT,
)

_RAIZ_REPOSITORIO = Path(__file__).resolve().parents[5]
_RUTA_POR_DEFECTO = _RAIZ_REPOSITORIO / "prompts" / "extract_v1.md"


@dataclass(frozen=True, slots=True)
class PromptExtraccion:
    """Texto del prompt con su versión y hash."""

    texto: str
    version: str
    hash_sha256: str


class PromptLoader:
    """Lee el prompt una vez y expone su hash estable."""

    def __init__(self, ruta: Path | None = None) -> None:
        self._ruta = Path(ruta) if ruta is not None else _RUTA_POR_DEFECTO
        self._prompt: PromptExtraccion | None = None

    def cargar(self) -> PromptExtraccion:
        if self._prompt is None:
            texto = self._ruta.read_text(encoding="utf-8")
            if not texto.strip():
                raise ValueError("El prompt de extracción está vacío")
            self._prompt = PromptExtraccion(
                texto=texto,
                version=VERSION_PROMPT,
                hash_sha256=hashlib.sha256(texto.encode("utf-8")).hexdigest(),
            )
        return self._prompt


def ruta_prompt_por_defecto() -> Path:
    return _RUTA_POR_DEFECTO
