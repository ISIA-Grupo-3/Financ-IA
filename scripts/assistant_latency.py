"""Latencia del asistente normativo para NFR-02 (C12).

Ejecuta 20 consultas de referencia (10 dentro del corpus + 4 fuera + 6
repeticiones de preguntas dentro, sin inventar preguntas nuevas), con pausas
para respetar la cuota gratuita. Mide P50/P95/P99 de la orquestación, la
recuperación y la generación.

Modos:
    --mode real       Gemini y embeddings reales.
    --mode simulado   Generación extractiva y recuperación léxica, sin red.
    --mode auto       Intenta real; si la cuota impide completar, mide simulado.

Uso:
    .venv\\Scripts\\python.exe scripts/assistant_latency.py --mode auto
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

_RAIZ = Path(__file__).resolve().parents[1]
for _ruta in (_RAIZ / "src", _RAIZ):
    if str(_ruta) not in sys.path:
        sys.path.insert(0, str(_ruta))

from tests.fixtures.preguntas_normativas import (  # noqa: E402
    PREGUNTAS_DENTRO,
    PREGUNTAS_FUERA,
)

from financia.api.composition import (  # noqa: E402
    crear_embedding_provider,
    crear_generador_normativo,
)
from financia.contexts.asesoria_normativa.application.ports import (  # noqa: E402
    FragmentoRecuperado,
)
from financia.contexts.asesoria_normativa.application.responder_consulta import (  # noqa: E402
    ResponderConsulta,
)
from financia.contexts.asesoria_normativa.infrastructure.embeddings import (  # noqa: E402
    SimulatedEmbeddingAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.generacion import (  # noqa: E402
    SimulatedLLMAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.rag_repository import (  # noqa: E402
    RagSqlAlchemyRepository,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (  # noqa: E402
    ConsultaNormativaSqlAlchemyRepository,
)
from financia.shared.infrastructure.config import get_settings  # noqa: E402
from financia.shared.infrastructure.db import (  # noqa: E402
    cerrar_engine,
    crear_engine,
)
from financia.shared.infrastructure.schema import crear_sessionmaker  # noqa: E402

_JSON_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "nfr02-asistente.json"
_MD_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "nfr02-asistente.md"
_MUESTRAS_POR_DEFECTO = 20
_PAUSA_POR_DEFECTO = 5.0
# 10 dentro + 4 fuera + 6 repeticiones de preguntas dentro = 20. No se
# inventan preguntas ni se cambia el conjunto de referencia del proyecto.
PREGUNTAS_MEDICION: tuple[str, ...] = (
    tuple(PREGUNTAS_DENTRO) + tuple(PREGUNTAS_FUERA) + tuple(PREGUNTAS_DENTRO[:6])
)


class LLMConRegistro:
    """Envuelve el LLM real para saber si la generación usó la cuota."""

    def __init__(self, proveedor) -> None:  # type: ignore[no-untyped-def]
        self._proveedor = proveedor
        self.modelo = proveedor.modelo
        self.version_prompt = getattr(proveedor, "version_prompt", "desconocida")
        self.llamadas = 0
        self.exitos = 0
        self.errores: list[str] = []
        self.latencias_ms: list[float] = []

    async def generar(
        self,
        *,
        pregunta: str,
        fragmentos: list[FragmentoRecuperado],
    ) -> str:
        self.llamadas += 1
        inicio = time.perf_counter()
        try:
            respuesta = await self._proveedor.generar(
                pregunta=pregunta, fragmentos=fragmentos
            )
        except Exception as exc:  # noqa: BLE001 - se reporta el error real
            self.errores.append(f"{type(exc).__name__}: {exc}")
            raise
        finally:
            self.latencias_ms.append((time.perf_counter() - inicio) * 1000)
        self.exitos += 1
        return respuesta


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        url = dotenv_values(_RAIZ / ".env").get("DATABASE_URL")
    if not url:
        raise RuntimeError("Define DATABASE_URL o crea .env")
    return url.replace("@db:", "@localhost:")


def percentil(valores: list[float], q: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    indice = max(0, math.ceil(q * len(ordenados)) - 1)
    return round(ordenados[min(indice, len(ordenados) - 1)], 2)


def _metricas(valores: list[float]) -> dict[str, float | int | None]:
    if not valores:
        return {
            "muestras": 0,
            "p50Ms": None,
            "p95Ms": None,
            "p99Ms": None,
            "maxMs": None,
            "promedioMs": None,
        }
    return {
        "muestras": len(valores),
        "p50Ms": percentil(valores, 0.50),
        "p95Ms": percentil(valores, 0.95),
        "p99Ms": percentil(valores, 0.99),
        "maxMs": round(max(valores), 2),
        "promedioMs": round(sum(valores) / len(valores), 2),
    }


async def _medir(
    *,
    modo: str,
    muestras: int,
    pausa: float,
    organizacion_id: UUID,
    max_errores_reales: int,
) -> dict[str, Any]:
    os.environ["DATABASE_URL"] = _database_url()
    settings = get_settings()
    engine = crear_engine(settings.database_url)
    totales: list[float] = []
    recuperaciones: list[float] = []
    generaciones: list[float] = []
    detalle: list[dict[str, Any]] = []
    degradados = 0
    estados: dict[str, int] = {}
    citas_total = 0
    llm_llamadas = 0
    llm_exitos = 0
    llm_errores: list[str] = []
    detenido_por_cuota = False

    try:
        fabrica = crear_sessionmaker(engine)
        async with fabrica() as session:
            for indice in range(muestras):
                llm_real: LLMConRegistro | None = None
                if modo == "real":
                    llm_real = LLMConRegistro(
                        crear_generador_normativo(settings)
                    )
                    llm = llm_real
                    embeddings = crear_embedding_provider(settings)
                else:
                    llm = SimulatedLLMAdapter()
                    embeddings = SimulatedEmbeddingAdapter(
                        modelo=settings.embedding_model,
                        dimensiones=settings.embedding_dimensions,
                    )
                inicio = time.perf_counter()
                try:
                    resultado = await ResponderConsulta(
                        recuperador=RagSqlAlchemyRepository(session),
                        consultas=ConsultaNormativaSqlAlchemyRepository(session),
                        embeddings=embeddings,
                        llm=llm,  # type: ignore[arg-type]
                    ).ejecutar(
                        organizacion_id=organizacion_id,
                        pregunta=PREGUNTAS_MEDICION[indice % len(PREGUNTAS_MEDICION)],
                    )
                    await session.commit()
                    total_ms = (time.perf_counter() - inicio) * 1000
                except Exception as exc:  # noqa: BLE001
                    await session.rollback()
                    if llm_real is not None:
                        llm_llamadas += llm_real.llamadas
                        llm_exitos += llm_real.exitos
                        llm_errores.extend(llm_real.errores)
                    detalle.append(
                        {
                            "indice": indice + 1,
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    )
                    if (
                        modo == "real"
                        and len(llm_errores) >= max_errores_reales
                    ):
                        detenido_por_cuota = True
                        break
                    continue
                if llm_real is not None:
                    llm_llamadas += llm_real.llamadas
                    llm_exitos += llm_real.exitos
                    llm_errores.extend(llm_real.errores)
                consulta = resultado.consulta
                totales.append(total_ms)
                recuperaciones.append(resultado.latencia_recuperacion_ms)
                generaciones.append(resultado.latencia_generacion_ms)
                degradados += int(resultado.degradado_lexico)
                citas_total += len(consulta.citas)
                estados[consulta.estado_respuesta.value] = (
                    estados.get(consulta.estado_respuesta.value, 0) + 1
                )
                detalle.append(
                    {
                        "indice": indice + 1,
                        "pregunta": consulta.pregunta,
                        "consultaId": str(consulta.id),
                        "estadoRespuesta": consulta.estado_respuesta.value,
                        "mejorPuntaje": (
                            float(consulta.mejor_puntaje)
                            if consulta.mejor_puntaje is not None
                            else None
                        ),
                        "citas": len(consulta.citas),
                        "degradadoLexico": resultado.degradado_lexico,
                        "latenciaTotalMs": round(total_ms, 2),
                        "latenciaRecuperacionMs": resultado.latencia_recuperacion_ms,
                        "latenciaGeneracionMs": resultado.latencia_generacion_ms,
                        "llmOk": (
                            None
                            if llm_real is None
                            else llm_real.exitos > 0
                        ),
                    }
                )
                if (
                    modo == "real"
                    and len(llm_errores) >= max_errores_reales
                ):
                    detenido_por_cuota = True
                    break
                if indice < muestras - 1 and pausa > 0:
                    await asyncio.sleep(pausa)
    finally:
        await cerrar_engine(engine)

    return {
        "modo": modo,
        "inicio": datetime.now(UTC).isoformat(),
        "modelo": settings.gemini_model if modo == "real" else "simulado-extractivo",
        "embeddingModelo": (
            settings.embedding_model if modo == "real" else "simulado-lexico"
        ),
        "pausaSegundos": pausa,
        "muestrasSolicitadas": muestras,
        "muestrasCompletadas": len(totales),
        "detenidoPorCuota": detenido_por_cuota,
        "erroresLlm": llm_errores[:10],
        "llamadasLlm": llm_llamadas if modo == "real" else None,
        "exitosLlm": llm_exitos if modo == "real" else None,
        "degradadosLexicos": degradados,
        "estados": estados,
        "citasTotal": citas_total,
        "metricas": {
            "total": _metricas(totales),
            "recuperacion": _metricas(recuperaciones),
            "generacion": _metricas(generaciones),
            "primerToken": {
                "muestras": 0,
                "p95Ms": None,
                "nota": (
                    "El endpoint no expone el primer token: el SSE entrega "
                    "etapas después de generar la respuesta completa."
                ),
            },
        },
        "detalle": detalle,
    }


def _evaluar(real: dict[str, Any]) -> dict[str, Any]:
    p95 = real["metricas"]["total"]["p95Ms"]
    p99 = real["metricas"]["total"]["p99Ms"]
    return {
        "muestrasSuficientes": real["muestrasCompletadas"] >= 20,
        "p95Cumple6000": p95 is not None and p95 <= 6000,
        "p99Cumple10000": p99 is not None and p99 <= 10000,
        "sinErroresLlm": not real["erroresLlm"],
        "primerTokenMedido": False,
    }


def _markdown(resultados: list[dict[str, Any]]) -> str:
    lineas = [
        "# NFR-02 — Latencia del asistente normativo (C12)",
        "",
        f"**Fecha:** {resultados[0]['inicio']}  ",
        "**Muestra:** 20 consultas de referencia: 10 dentro del corpus, "
        "4 fuera y 6 repeticiones de preguntas dentro. No se inventaron "
        "preguntas.",
        "",
        "| Corrida | Muestras | Modelo | P50 total | P95 total | P99 total | "
        "P95 recuperación | P95 generación | Errores LLM | Degradados léxicos |",
        "| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for resultado in resultados:
        metricas = resultado["metricas"]
        lineas.append(
            f"| {resultado['modo']} | {resultado['muestrasCompletadas']} | "
            f"`{resultado['modelo']}` | {metricas['total']['p50Ms']} | "
            f"{metricas['total']['p95Ms']} | {metricas['total']['p99Ms']} | "
            f"{metricas['recuperacion']['p95Ms']} | "
            f"{metricas['generacion']['p95Ms']} | "
            f"{len(resultado['erroresLlm'])} | "
            f"{resultado['degradadosLexicos']} |"
        )
    lineas.extend(
        [
            "",
            "## Evaluación",
            "",
            "| Criterio | Resultado |",
            "| :--- | :--- |",
        ]
    )
    for resultado in resultados:
        evaluacion = _evaluar(resultado)
        for nombre, valor in evaluacion.items():
            lineas.append(
                f"| {resultado['modo']} · `{nombre}` | "
                f"{'PASS' if valor else 'NO CUMPLE / NO MEDIDO'} |"
            )
    lineas.extend(
        [
            "",
            "## Límite conocido",
            "",
            "El primer token no se mide: el endpoint entrega la respuesta "
            "completa y luego emite las etapas SSE. Por tanto, NFR-02 no puede "
            "declararse cumplido en su totalidad con la implementación actual.",
            "",
        ]
    )
    return "\n".join(lineas)


async def _cli() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mode", choices=("real", "simulado", "auto"), default="auto"
    )
    parser.add_argument("--samples", type=int, default=_MUESTRAS_POR_DEFECTO)
    parser.add_argument("--pause", type=float, default=_PAUSA_POR_DEFECTO)
    parser.add_argument("--max-errores-reales", type=int, default=3)
    parser.add_argument(
        "--organizacion-id",
        type=UUID,
        default=UUID("11111111-1111-1111-1111-111111111111"),
    )
    parser.add_argument("--json-out", type=Path, default=_JSON_POR_DEFECTO)
    parser.add_argument("--md-out", type=Path, default=_MD_POR_DEFECTO)
    args = parser.parse_args()

    resultados: list[dict[str, Any]] = []
    if args.mode in {"real", "auto"}:
        real = await _medir(
            modo="real",
            muestras=args.samples,
            pausa=args.pause,
            organizacion_id=args.organizacion_id,
            max_errores_reales=args.max_errores_reales,
        )
        real["evaluacion"] = _evaluar(real)
        resultados.append(real)
        necesita_simulado = (
            args.mode == "auto"
            and (
                real["muestrasCompletadas"] < args.samples
                or bool(real["erroresLlm"])
            )
        )
    else:
        necesita_simulado = args.mode == "simulado"

    if args.mode == "simulado" or necesita_simulado:
        simulado = await _medir(
            modo="simulado",
            muestras=args.samples,
            pausa=0.1,
            organizacion_id=args.organizacion_id,
            max_errores_reales=args.max_errores_reales,
        )
        simulado["evaluacion"] = _evaluar(simulado)
        resultados.append(simulado)

    salida = {
        "inicio": datetime.now(UTC).isoformat(),
        "preguntasReferencia": len(PREGUNTAS_MEDICION),
        "resultados": resultados,
    }
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(
        json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    args.md_out.write_text(_markdown(resultados), encoding="utf-8")
    resumen = [
        {
            "modo": resultado["modo"],
            "muestras": resultado["muestrasCompletadas"],
            "p95TotalMs": resultado["metricas"]["total"]["p95Ms"],
            "p99TotalMs": resultado["metricas"]["total"]["p99Ms"],
            "erroresLlm": len(resultado["erroresLlm"]),
            "degradadosLexicos": resultado["degradadosLexicos"],
            "evaluacion": resultado["evaluacion"],
        }
        for resultado in resultados
    ]
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(_cli()))
