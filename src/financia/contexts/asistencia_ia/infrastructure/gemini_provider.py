"""Adaptador real de Google AI Studio (Gemini) detrás de `LLMProvider`.

Usa `google-genai` con salida estructurada validada por Pydantic. Si el JSON no
valida, hace **un** segundo intento con una instrucción de corrección y registra
el fallo; si vuelve a fallar, levanta `RespuestaInvalidaError` (no reintentable
en la capa de resiliencia).
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from pydantic import ValidationError

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    ExtraccionSoportada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.llm_errors import (
    ErrorLLM,
    ProveedorNoDisponibleError,
    RespuestaInvalidaError,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.contexts.asistencia_ia.infrastructure.prompt_loader import (
    PromptLoader,
)


def _limpiar_json(texto: str) -> str:
    limpio = texto.strip()
    if limpio.startswith("```"):
        limpio = limpio.removeprefix("```json").removeprefix("```")
        if limpio.endswith("```"):
            limpio = limpio[:-3]
    return limpio.strip()


class GeminiAdapter:
    """Extracción multimodal con Gemini y salida estructurada."""

    proveedor = "gemini"

    def __init__(
        self,
        *,
        api_key: str | None,
        modelo: str,
        timeout_segundos: float = 12.0,
        prompt_loader: PromptLoader | None = None,
        logger: LLMCallLogger | None = None,
        cliente: Any | None = None,
    ) -> None:
        self.modelo = modelo
        self._api_key = api_key
        self._timeout_segundos = timeout_segundos
        self._prompt = (prompt_loader or PromptLoader()).cargar()
        self.version_prompt = self._prompt.version
        self.prompt_hash = self._prompt.hash_sha256
        self._logger = logger
        self._cliente = cliente

    def _obtener_cliente(self) -> Any:
        if self._cliente is not None:
            return self._cliente
        if not self._api_key:
            raise ProveedorNoDisponibleError(
                "GEMINI_API_KEY no está configurada; use LLM_MODE=simulated "
                "para la demostración local."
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
        except Exception as exc:  # noqa: BLE001 - se traduce a error del puerto
            raise ProveedorNoDisponibleError(
                "No fue posible inicializar el cliente de Gemini."
            ) from exc
        return self._cliente

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        from google.genai import types

        cliente = self._obtener_cliente()
        sha = hashlib.sha256(solicitud.contenido).hexdigest()
        inicio_total = time.perf_counter()
        config = types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=ExtraccionSoportada,
            http_options=types.HttpOptions(
                timeout=int(self._timeout_segundos * 1000)
            ),
        )
        parte = types.Part.from_bytes(
            data=solicitud.contenido, mime_type=solicitud.content_type
        )

        texto, tokens_entrada, tokens_salida, latencia = await self._llamar(
            cliente=cliente,
            contents=[self._prompt.texto, parte],
            config=config,
            solicitud=solicitud,
            sha=sha,
            intento_validacion=1,
        )
        try:
            datos = ExtraccionSoportada.model_validate_json(_limpiar_json(texto))
            self._registrar(
                solicitud=solicitud,
                sha=sha,
                intento_validacion=1,
                latencia_ms=latencia,
                resultado="ok",
                tokens_entrada=tokens_entrada,
                tokens_salida=tokens_salida,
            )
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            self._registrar(
                solicitud=solicitud,
                sha=sha,
                intento_validacion=1,
                latencia_ms=latencia,
                resultado="json_invalido",
                codigo_error=type(exc).__name__,
                tokens_entrada=tokens_entrada,
                tokens_salida=tokens_salida,
            )
            correccion = (
                self._prompt.texto
                + "\n\nCORRECCIÓN OBLIGATORIA: la respuesta anterior no cumplió "
                "el esquema JSON. Devuelve únicamente un objeto JSON válido con "
                "los cinco campos y confianza entre 0 y 1. No agregues markdown.\n"
                f"Respuesta anterior: {texto[:4000]}"
            )
            texto, tokens_entrada, tokens_salida, latencia = await self._llamar(
                cliente=cliente,
                contents=[correccion, parte],
                config=config,
                solicitud=solicitud,
                sha=sha,
                intento_validacion=2,
            )
            try:
                datos = ExtraccionSoportada.model_validate_json(
                    _limpiar_json(texto)
                )
            except (ValidationError, ValueError, json.JSONDecodeError) as exc2:
                self._registrar(
                    solicitud=solicitud,
                    sha=sha,
                    intento_validacion=2,
                    latencia_ms=latencia,
                    resultado="json_invalido",
                    codigo_error=type(exc2).__name__,
                    tokens_entrada=tokens_entrada,
                    tokens_salida=tokens_salida,
                )
                raise RespuestaInvalidaError(
                    "El proveedor no devolvió la salida estructurada válida "
                    "después de la corrección."
                ) from exc2
            self._registrar(
                solicitud=solicitud,
                sha=sha,
                intento_validacion=2,
                latencia_ms=latencia,
                resultado="ok_correccion",
                tokens_entrada=tokens_entrada,
                tokens_salida=tokens_salida,
            )
        return ExtraccionRealizada(
            datos=datos,
            modelo=self.modelo,
            version_prompt=self.version_prompt,
            prompt_hash=self.prompt_hash,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
            desde_cache=False,
            latencia_ms=round(
                (time.perf_counter() - inicio_total) * 1000, 2
            ),
            archivo_sha256=sha,
        )

    async def _llamar(
        self,
        *,
        cliente: Any,
        contents: list[Any],
        config: Any,
        solicitud: SolicitudExtraccion,
        sha: str,
        intento_validacion: int,
    ) -> tuple[str, int | None, int | None, float]:
        from google.genai import errors as genai_errors

        inicio = time.perf_counter()
        try:
            respuesta = await cliente.aio.models.generate_content(
                model=self.modelo,
                contents=contents,
                config=config,
            )
        except genai_errors.APIError as exc:
            codigo = getattr(exc, "code", None)
            if codigo is None or int(codigo) >= 500 or int(codigo) == 429:
                raise ProveedorNoDisponibleError(
                    f"Gemini respondió {codigo}."
                ) from exc
            raise ErrorLLM(f"Gemini rechazó la solicitud ({codigo}).") from exc
        except ErrorLLM:
            raise
        except Exception as exc:  # noqa: BLE001 - red, DNS, TLS, etc.
            raise ProveedorNoDisponibleError(
                "No fue posible contactar al proveedor LLM."
            ) from exc

        latencia = (time.perf_counter() - inicio) * 1000
        texto = getattr(respuesta, "text", None)
        if not texto:
            raise RespuestaInvalidaError(
                "El proveedor devolvió una respuesta vacía."
            )
        uso = getattr(respuesta, "usage_metadata", None)
        tokens_entrada = getattr(uso, "prompt_token_count", None)
        tokens_salida = getattr(uso, "candidates_token_count", None)
        return texto, tokens_entrada, tokens_salida, latencia

    def _registrar(
        self,
        *,
        solicitud: SolicitudExtraccion,
        sha: str,
        intento_validacion: int,
        latencia_ms: float,
        resultado: str,
        codigo_error: str | None = None,
        tokens_entrada: int | None = None,
        tokens_salida: int | None = None,
    ) -> None:
        if self._logger is None:
            return
        self._logger.registrar(
            proveedor=self.proveedor,
            modelo=self.modelo,
            version_prompt=self.version_prompt,
            prompt_hash=self.prompt_hash,
            archivo_sha256=sha,
            content_type=solicitud.content_type,
            tamano_bytes=len(solicitud.contenido),
            intento=1,
            intentos_totales=1,
            intento_validacion=intento_validacion,
            latencia_ms=latencia_ms,
            resultado=resultado,
            codigo_error=codigo_error,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
        )
