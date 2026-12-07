"""Registro append-only de llamadas al proveedor LLM.

Cada línea de `evidence/e2/llm-calls.jsonl` es un intento real con latencia,
modelo, tokens disponibles y resultado. Nunca se guarda el contenido del
Soporte, el nombre del archivo, NIT ni nombres de proveedores.
"""

from __future__ import annotations

import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class LLMCallLogger:
    """Escribe intentos en JSON Lines con exclusión mutua en el proceso."""

    def __init__(self, ruta: str | Path, *, truncar: bool = False) -> None:
        self._ruta = Path(ruta)
        self._lock = threading.Lock()
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        if truncar:
            self._ruta.write_text("", encoding="utf-8")

    @property
    def ruta(self) -> Path:
        return self._ruta

    def registrar(
        self,
        *,
        proveedor: str,
        modelo: str,
        version_prompt: str,
        prompt_hash: str,
        archivo_sha256: str,
        content_type: str,
        tamano_bytes: int,
        intento: int,
        latencia_ms: float,
        resultado: str,
        intentos_totales: int | None = None,
        codigo_error: str | None = None,
        tokens_entrada: int | None = None,
        tokens_salida: int | None = None,
        intento_validacion: int | None = None,
    ) -> None:
        registro: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "proveedor": proveedor,
            "modelo": modelo,
            "version_prompt": version_prompt,
            "prompt_hash": prompt_hash,
            "archivo_sha256": archivo_sha256,
            "content_type": content_type,
            "tamano_bytes": tamano_bytes,
            "intento": intento,
            "intentos_totales": intentos_totales,
            "intento_validacion": intento_validacion,
            "latencia_ms": round(latencia_ms, 2),
            "resultado": resultado,
            "codigo_error": codigo_error,
            "tokens_entrada": tokens_entrada,
            "tokens_salida": tokens_salida,
        }
        linea = json.dumps(registro, ensure_ascii=False, separators=(",", ":"))
        with self._lock:
            with self._ruta.open("a", encoding="utf-8", newline="\n") as archivo:
                archivo.write(linea + "\n")
