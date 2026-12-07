"""Cadena de resiliencia del proveedor LLM (NFR-06).

Timeout por intento, 3 reintentos con esperas de 1, 2 y 4 s, circuit breaker
tras 5 fallos en 60 s abierto 30 s y aviso inmediato cuando el circuito está
abierto. Aplica la caché por sha256 antes de tocar al proveedor.
"""

from __future__ import annotations

import asyncio
import hashlib
import time
from collections.abc import Awaitable, Callable

from financia.contexts.asistencia_ia.application.llm_contracts import (
    ExtraccionRealizada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.llm_errors import (
    CircuitoAbiertoError,
    ErrorLLM,
    ProveedorNoDisponibleError,
    TiempoAgotadoError,
)
from financia.contexts.asistencia_ia.application.ports import LLMProvider
from financia.contexts.asistencia_ia.infrastructure.circuit_breaker import (
    CircuitBreaker,
)
from financia.contexts.asistencia_ia.infrastructure.extraction_cache import (
    ExtractionCache,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.shared.domain.errors import LlmNoDisponibleError

ESPERAS_REINTENTO: tuple[float, ...] = (1.0, 2.0, 4.0)
_INTENTOS_TOTALES = 1 + len(ESPERAS_REINTENTO)


class ResilientProvider:
    """Envoltorio de resiliencia que implementa `LLMProvider`."""

    def __init__(
        self,
        *,
        proveedor: LLMProvider,
        cache: ExtractionCache,
        logger: LLMCallLogger,
        breaker: CircuitBreaker | None = None,
        timeout_segundos: float = 12.0,
        dormir: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._proveedor = proveedor
        self._cache = cache
        self._logger = logger
        self._breaker = breaker or CircuitBreaker()
        self._timeout = timeout_segundos
        self._dormir = dormir
        self.modelo = proveedor.modelo
        self.version_prompt = proveedor.version_prompt
        self.prompt_hash = proveedor.prompt_hash

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        sha = hashlib.sha256(solicitud.contenido).hexdigest()
        cacheada = self._cache.obtener(
            sha,
            modelo=self.modelo,
            version_prompt=self.version_prompt,
            prompt_hash=self.prompt_hash,
        )
        if cacheada is not None:
            self._registrar(
                solicitud=solicitud,
                sha=sha,
                intento=0,
                latencia_ms=0.0,
                resultado="cache_hit",
                tokens_entrada=cacheada.tokens_entrada,
                tokens_salida=cacheada.tokens_salida,
            )
            return cacheada

        ultimo_error: ErrorLLM | None = None
        for intento in range(1, _INTENTOS_TOTALES + 1):
            if intento > 1:
                await self._dormir(ESPERAS_REINTENTO[intento - 2])
            try:
                await self._breaker.antes_de_llamar()
            except CircuitoAbiertoError as exc:
                self._registrar(
                    solicitud=solicitud,
                    sha=sha,
                    intento=intento,
                    latencia_ms=0.0,
                    resultado="circuito_abierto",
                    codigo_error="CircuitoAbiertoError",
                )
                raise LlmNoDisponibleError(str(exc)) from exc

            inicio = time.perf_counter()
            try:
                resultado = await asyncio.wait_for(
                    self._proveedor.extraer(solicitud),
                    timeout=self._timeout,
                )
            except TimeoutError:
                ultimo_error = TiempoAgotadoError(
                    "La extracción excedió el timeout configurado."
                )
                self._fallo(intento, solicitud, sha, inicio, ultimo_error)
            except ErrorLLM as exc:
                ultimo_error = exc
                self._fallo(intento, solicitud, sha, inicio, exc)
            except Exception:  # noqa: BLE001 - se traduce al puerto
                ultimo_error = ProveedorNoDisponibleError(
                    "Fallo no controlado del proveedor LLM."
                )
                self._fallo(intento, solicitud, sha, inicio, ultimo_error)
            else:
                await self._breaker.registrar_exito()
                self._cache.guardar(resultado)
                self._registrar(
                    solicitud=solicitud,
                    sha=sha,
                    intento=intento,
                    latencia_ms=(time.perf_counter() - inicio) * 1000,
                    resultado="ok",
                    tokens_entrada=resultado.tokens_entrada,
                    tokens_salida=resultado.tokens_salida,
                )
                return resultado

            await self._breaker.registrar_fallo()
            if (
                not ultimo_error.reintentable
                or intento == _INTENTOS_TOTALES
                or await self._breaker.esta_abierto()
            ):
                break

        detalle = (
            str(ultimo_error)
            if ultimo_error is not None
            else "El proveedor no respondió."
        )
        raise LlmNoDisponibleError(
            "El proveedor LLM no respondió tras los reintentos; "
            "registre el gasto manualmente. "
            f"Detalle: {detalle}"
        )

    def _fallo(
        self,
        intento: int,
        solicitud: SolicitudExtraccion,
        sha: str,
        inicio: float,
        error: ErrorLLM,
    ) -> None:
        self._registrar(
            solicitud=solicitud,
            sha=sha,
            intento=intento,
            latencia_ms=(time.perf_counter() - inicio) * 1000,
            resultado="error",
            codigo_error=type(error).__name__,
        )

    def _registrar(
        self,
        *,
        solicitud: SolicitudExtraccion,
        sha: str,
        intento: int,
        latencia_ms: float,
        resultado: str,
        codigo_error: str | None = None,
        tokens_entrada: int | None = None,
        tokens_salida: int | None = None,
    ) -> None:
        self._logger.registrar(
            proveedor=getattr(self._proveedor, "proveedor", "desconocido"),
            modelo=self.modelo,
            version_prompt=self.version_prompt,
            prompt_hash=self.prompt_hash,
            archivo_sha256=sha,
            content_type=solicitud.content_type,
            tamano_bytes=len(solicitud.contenido),
            intento=intento,
            intentos_totales=_INTENTOS_TOTALES,
            latencia_ms=latencia_ms,
            resultado=resultado,
            codigo_error=codigo_error,
            tokens_entrada=tokens_entrada,
            tokens_salida=tokens_salida,
        )
