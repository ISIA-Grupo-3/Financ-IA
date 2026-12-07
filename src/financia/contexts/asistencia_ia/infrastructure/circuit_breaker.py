"""Circuit breaker de NFR-06: 5 fallos en 60 s, abierto 30 s."""

from __future__ import annotations

import asyncio
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from financia.contexts.asistencia_ia.application.llm_errors import (
    CircuitoAbiertoError,
)


@dataclass(frozen=True, slots=True)
class EstadoCircuito:
    abierto: bool
    fallos_en_ventana: int
    abierto_hasta: float | None


class CircuitBreaker:
    """Estado local al proceso (AD-05); el piloto corre una instancia."""

    def __init__(
        self,
        *,
        umbral_fallos: int = 5,
        ventana_segundos: float = 60.0,
        abierto_segundos: float = 30.0,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        if umbral_fallos < 1:
            raise ValueError("El umbral de fallos debe ser positivo")
        self._umbral = umbral_fallos
        self._ventana = ventana_segundos
        self._abierto_segundos = abierto_segundos
        self._reloj = reloj
        self._fallos: deque[float] = deque()
        self._abierto_hasta: float | None = None
        self._probando = False
        self._lock = asyncio.Lock()

    async def antes_de_llamar(self) -> None:
        async with self._lock:
            ahora = self._reloj()
            if self._abierto_hasta is not None and ahora < self._abierto_hasta:
                raise CircuitoAbiertoError(
                    "El circuito del proveedor LLM está abierto; "
                    "se reintenta automáticamente al vencer la ventana."
                )
            if self._abierto_hasta is not None and ahora >= self._abierto_hasta:
                # Medio abierto: se permite una única llamada de prueba.
                self._abierto_hasta = None
                self._probando = True
            elif self._probando:
                raise CircuitoAbiertoError(
                    "El circuito está probando la recuperación del proveedor."
                )

    async def registrar_exito(self) -> None:
        async with self._lock:
            self._fallos.clear()
            self._abierto_hasta = None
            self._probando = False

    async def registrar_fallo(self) -> None:
        async with self._lock:
            ahora = self._reloj()
            if self._probando:
                self._probando = False
                self._abrir(ahora)
                return
            while self._fallos and ahora - self._fallos[0] > self._ventana:
                self._fallos.popleft()
            self._fallos.append(ahora)
            if len(self._fallos) >= self._umbral:
                self._abrir(ahora)

    async def esta_abierto(self) -> bool:
        async with self._lock:
            return (
                self._abierto_hasta is not None
                and self._reloj() < self._abierto_hasta
            )

    async def estado(self) -> EstadoCircuito:
        async with self._lock:
            ahora = self._reloj()
            while self._fallos and ahora - self._fallos[0] > self._ventana:
                self._fallos.popleft()
            return EstadoCircuito(
                abierto=(
                    self._abierto_hasta is not None
                    and ahora < self._abierto_hasta
                ),
                fallos_en_ventana=len(self._fallos),
                abierto_hasta=self._abierto_hasta,
            )

    def _abrir(self, ahora: float) -> None:
        self._abierto_hasta = ahora + self._abierto_segundos
