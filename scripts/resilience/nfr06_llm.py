# ruff: noqa: E402
"""Medición reproducible de NFR-06 con un proveedor simulado que responde 503.

Comando:
    .venv\\Scripts\\python.exe scripts/resilience/nfr06_llm.py

Deja cada intento en `evidence/e2/llm-calls.jsonl` y verifica:
- 3 reintentos con esperas reales de 1, 2 y 4 s;
- circuit breaker abierto tras 5 fallos en 60 s durante 30 s;
- aviso al usuario en menos de 1.000 ms cuando el circuito ya está abierto.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(_RAIZ / "src"))

from financia.contexts.asistencia_ia.application.llm_contracts import (  # noqa: E402
    ExtraccionRealizada,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.llm_errors import (
    ProveedorNoDisponibleError,
)
from financia.contexts.asistencia_ia.infrastructure.circuit_breaker import (
    CircuitBreaker,
)
from financia.contexts.asistencia_ia.infrastructure.extraction_cache import (
    ExtractionCache,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.contexts.asistencia_ia.infrastructure.prompt_loader import (
    PromptLoader,
)
from financia.contexts.asistencia_ia.infrastructure.resilient_provider import (
    ResilientProvider,
)
from financia.shared.domain.errors import LlmNoDisponibleError

_PROMPT = PromptLoader().cargar()


class Proveedor503:
    """Proveedor de prueba que nunca responde; no consume cuota."""

    proveedor = "simulado-503"
    modelo = "simulado-503"
    version_prompt = _PROMPT.version
    prompt_hash = _PROMPT.hash_sha256

    def __init__(self) -> None:
        self.llamadas = 0

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        self.llamadas += 1
        raise ProveedorNoDisponibleError(
            "503 Service Unavailable (inyección NFR-06)"
        )


async def main(json_out: Path | None = None) -> dict:
    raiz = Path(__file__).resolve().parents[2]
    evidencia = raiz / "evidence" / "e2" / "llm-calls.jsonl"
    cache = raiz / ".cache" / "nfr06"
    logger = LLMCallLogger(evidencia, truncar=True)
    proveedor = Proveedor503()
    esperas: list[float] = []

    async def dormir(segundos: float) -> None:
        esperas.append(segundos)
        await asyncio.sleep(segundos)

    resiliente = ResilientProvider(
        proveedor=proveedor,
        cache=ExtractionCache(cache),
        logger=logger,
        breaker=CircuitBreaker(),
        timeout_segundos=1.0,
        dormir=dormir,
    )
    solicitud = SolicitudExtraccion(
        contenido=b"factura de prueba NFR-06",
        content_type="application/pdf",
        nombre_archivo="factura-nfr06.pdf",
    )

    inicio = time.perf_counter()
    try:
        await resiliente.extraer(solicitud)
    except LlmNoDisponibleError:
        pass
    primera_duracion = time.perf_counter() - inicio
    llamadas_primera = proveedor.llamadas

    inicio = time.perf_counter()
    try:
        await resiliente.extraer(solicitud)
    except LlmNoDisponibleError:
        pass
    segunda_duracion = time.perf_counter() - inicio
    llamadas_segunda = proveedor.llamadas
    estado = await resiliente._breaker.estado()

    inicio = time.perf_counter()
    try:
        await resiliente.extraer(solicitud)
    except LlmNoDisponibleError:
        pass
    aviso_ms = (time.perf_counter() - inicio) * 1000

    lineas = [
        json.loads(linea)
        for linea in evidencia.read_text(encoding="utf-8").splitlines()
    ]
    marcas = [datetime.fromisoformat(linea["ts"]) for linea in lineas]
    inicio_traza = marcas[0] if marcas else None
    relativas = (
        [round((marca - inicio_traza).total_seconds(), 3) for marca in marcas]
        if inicio_traza is not None
        else []
    )
    ahora = time.monotonic()
    restante = (
        round(estado.abierto_hasta - ahora, 3)
        if estado.abierto_hasta is not None
        else None
    )
    resumen = {
        "inicio": datetime.now(UTC).isoformat(),
        "esperas_reintento_solicitadas_segundos": esperas,
        "esperas_reales_entre_intentos_segundos": [
            round(relativas[i] - relativas[i - 1], 3)
            for i in range(1, min(len(relativas), 5))
        ],
        "marcas_tiempo_relativas_segundos": relativas,
        "llamadas_primera_operacion": llamadas_primera,
        "duracion_primera_operacion_segundos": round(primera_duracion, 3),
        "llamadas_despues_segunda_operacion": llamadas_segunda,
        "duracion_segunda_operacion_segundos": round(segunda_duracion, 3),
        "circuito_abierto": estado.abierto,
        "fallos_en_ventana": estado.fallos_en_ventana,
        "circuito_abierto_restante_segundos": restante,
        "aviso_circuito_abierto_ms": round(aviso_ms, 3),
        "eventos_evidencia": len(lineas),
        "resultados": [linea["resultado"] for linea in lineas],
        "evidencia": str(evidencia.relative_to(raiz)),
    }
    if json_out is not None:
        try:
            resumen["json"] = str(json_out.resolve().relative_to(raiz))
        except ValueError:
            resumen["json"] = str(json_out)
        json_out.parent.mkdir(parents=True, exist_ok=True)
        json_out.write_text(
            json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return resumen


def _cli() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json-out",
        type=Path,
        default=(
            Path(__file__).resolve().parents[2]
            / "evidence"
            / "e2"
            / "nfr06-resiliencia.json"
        ),
    )
    args = parser.parse_args()
    resultado = asyncio.run(main(args.json_out))
    assert resultado["esperas_reintento_solicitadas_segundos"] == [1.0, 2.0, 4.0]
    assert resultado["llamadas_primera_operacion"] == 4
    assert resultado["llamadas_despues_segunda_operacion"] == 5
    assert resultado["circuito_abierto"] is True
    assert resultado["fallos_en_ventana"] >= 5
    assert resultado["aviso_circuito_abierto_ms"] < 1000
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
