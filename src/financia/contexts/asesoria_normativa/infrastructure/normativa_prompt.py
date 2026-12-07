"""Prompt versionado de la respuesta normativa."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

VERSION_PROMPT_NORMATIVA = "normativa@1.0.0"
_RAIZ = Path(__file__).resolve().parents[5]
_RUTA = _RAIZ / "prompts" / "normativa_v1.md"


@dataclass(frozen=True, slots=True)
class PromptNormativa:
    texto: str
    version: str
    hash_sha256: str


class NormativaPromptLoader:
    def __init__(self, ruta: Path | None = None) -> None:
        self._ruta = Path(ruta) if ruta is not None else _RUTA
        self._prompt: PromptNormativa | None = None

    def cargar(self) -> PromptNormativa:
        if self._prompt is None:
            texto = self._ruta.read_text(encoding="utf-8")
            if not texto.strip():
                raise ValueError("El prompt normativo está vacío")
            self._prompt = PromptNormativa(
                texto=texto,
                version=VERSION_PROMPT_NORMATIVA,
                hash_sha256=hashlib.sha256(texto.encode("utf-8")).hexdigest(),
            )
        return self._prompt
