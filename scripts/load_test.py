"""Prueba de carga async para NFR-01 y NFR-04 (C12).

Genera una tasa de llegada configurable (abierta), mide latencia por endpoint y
calcula P50/P95/P99, tasa de 5xx y throughput sostenido. Escribe JSON y Markdown.

Uso:
    .venv\\Scripts\\python.exe scripts/load_test.py --rps 20 --duration 60

El manifiesto debe existir (`scripts/seed_carga.py --reset`). No inventa
endpoints: usa solo rutas de `contracts/openapi.yaml`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import random
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

_RAIZ = Path(__file__).resolve().parents[1]
_MANIFIESTO_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "carga-seed.json"
_JSON_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "load-nfr01.json"
_MD_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "load-nfr01.md"


def _ruta_visible(ruta: Path) -> str:
    try:
        return str(ruta.resolve().relative_to(_RAIZ))
    except ValueError:
        return str(ruta)


def percentil(valores: list[float], q: float) -> float | None:
    """Percentil nearest-rank: el menor valor con rango >= q."""

    if not valores:
        return None
    if not 0 < q <= 1:
        raise ValueError("El percentil debe estar en (0, 1]")
    ordenados = sorted(valores)
    indice = max(0, math.ceil(q * len(ordenados)) - 1)
    return round(ordenados[min(indice, len(ordenados) - 1)], 2)


def _resumen_latencias(valores: list[float]) -> dict[str, float | int | None]:
    if not valores:
        return {
            "muestras": 0,
            "minMs": None,
            "p50Ms": None,
            "p95Ms": None,
            "p99Ms": None,
            "maxMs": None,
            "promedioMs": None,
        }
    return {
        "muestras": len(valores),
        "minMs": round(min(valores), 2),
        "p50Ms": percentil(valores, 0.50),
        "p95Ms": percentil(valores, 0.95),
        "p99Ms": percentil(valores, 0.99),
        "maxMs": round(max(valores), 2),
        "promedioMs": round(sum(valores) / len(valores), 2),
    }


def _cabeceras(org: dict[str, Any]) -> dict[str, str]:
    return {
        "X-Organizacion-Id": org["id"],
        "X-User-Id": org["usuarioId"],
        "X-Rol": "tesorero",
    }


def _gastos_de(conv: dict[str, Any], estado: str) -> list[dict[str, Any]]:
    return [g for g in conv["gastos"] if g["estado"] == estado]


def construir_peticiones(
    manifest: dict[str, Any],
    *,
    total: int,
    confirm_ratio: float,
    semilla: int,
) -> list[dict[str, Any]]:
    """Construye la mezcla 95 % lectura / 5 % confirmación (configurable)."""

    rng = random.Random(semilla)
    organizaciones = manifest["organizaciones"]
    if not organizaciones:
        raise ValueError("El manifiesto de carga no tiene organizaciones")

    confirmaciones = int(round(total * confirm_ratio))
    propuestos: list[dict[str, Any]] = []
    for org in organizaciones:
        for conv in org["convenios"]:
            for gasto in _gastos_de(conv, "Propuesto"):
                propuestos.append(
                    {
                        "org": org,
                        "convenio": conv,
                        "gasto": gasto,
                    }
                )
    if confirmaciones > len(propuestos):
        raise ValueError(
            "La mezcla pide más confirmaciones que Gastos Propuestos sembrados: "
            f"{confirmaciones} > {len(propuestos)}"
        )
    rng.shuffle(propuestos)
    asignadas = propuestos[:confirmaciones]
    indice_confirmacion = 0

    peticiones: list[dict[str, Any]] = []
    for posicion in range(total):
        es_confirmacion = posicion < confirmaciones
        if es_confirmacion:
            asignada = asignadas[indice_confirmacion]
            indice_confirmacion += 1
            org = asignada["org"]
            conv = asignada["convenio"]
            gasto = asignada["gasto"]
            peticiones.append(
                {
                    "tipo": "confirmacion",
                    "metodo": "POST",
                    "plantilla": "/api/v1/gastos/{gastoId}/confirmacion",
                    "ruta": f"/api/v1/gastos/{gasto['id']}/confirmacion",
                    "headers": {
                        **_cabeceras(org),
                        "Idempotency-Key": f"carga-{posicion:05d}",
                    },
                    "json": {"rubroId": gasto["rubroId"]},
                }
            )
            continue

        org = rng.choice(organizaciones)
        conv = rng.choice(org["convenios"])
        confirmados = _gastos_de(conv, "Confirmado")
        sorteado = rng.random()
        if sorteado < 0.20:
            peticiones.append(
                {
                    "tipo": "lectura",
                    "metodo": "GET",
                    "plantilla": "/api/v1/convenios",
                    "ruta": "/api/v1/convenios?page=1&pageSize=10",
                    "headers": _cabeceras(org),
                }
            )
        elif sorteado < 0.40:
            peticiones.append(
                {
                    "tipo": "lectura",
                    "metodo": "GET",
                    "plantilla": "/api/v1/convenios/{convenioId}",
                    "ruta": f"/api/v1/convenios/{conv['id']}",
                    "headers": _cabeceras(org),
                }
            )
        elif sorteado < 0.60:
            peticiones.append(
                {
                    "tipo": "lectura",
                    "metodo": "GET",
                    "plantilla": "/api/v1/gastos",
                    "ruta": (
                        f"/api/v1/gastos?convenioId={conv['id']}"
                        "&page=1&pageSize=5"
                    ),
                    "headers": _cabeceras(org),
                }
            )
        elif sorteado < 0.80 and confirmados:
            gasto = rng.choice(confirmados)
            peticiones.append(
                {
                    "tipo": "lectura",
                    "metodo": "GET",
                    "plantilla": "/api/v1/gastos/{gastoId}",
                    "ruta": f"/api/v1/gastos/{gasto['id']}",
                    "headers": _cabeceras(org),
                }
            )
        else:
            rubro = rng.choice(conv["rubros"])
            peticiones.append(
                {
                    "tipo": "lectura",
                    "metodo": "GET",
                    "plantilla": (
                        "/api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo"
                    ),
                    "ruta": (
                        f"/api/v1/convenios/{conv['id']}"
                        f"/rubros/{rubro['id']}/saldo"
                    ),
                    "headers": _cabeceras(org),
                }
            )

    rng.shuffle(peticiones)
    return peticiones


async def _esperar_hasta(instante: float) -> float:
    ahora = time.perf_counter()
    if instante > ahora:
        await asyncio.sleep(instante - ahora)
    return max(0.0, (time.perf_counter() - instante) * 1000)


async def ejecutar(
    *,
    base_url: str,
    rps: float,
    duracion: float,
    confirm_ratio: float,
    max_in_flight: int,
    timeout: float,
    semilla: int,
    manifest_path: Path,
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    total = max(1, int(round(rps * duracion)))
    peticiones = construir_peticiones(
        manifest,
        total=total,
        confirm_ratio=confirm_ratio,
        semilla=semilla,
    )
    limites = httpx.Limits(
        max_connections=max_in_flight,
        max_keepalive_connections=max_in_flight,
    )
    semaforo = asyncio.Semaphore(max_in_flight)
    resultados: list[dict[str, Any]] = []
    inicio = time.perf_counter()

    async with httpx.AsyncClient(
        base_url=base_url,
        timeout=timeout,
        limits=limites,
        headers={"User-Agent": "financia-load-test/1.0"},
    ) as cliente:

        async def una(posicion: int, spec: dict[str, Any]) -> None:
            atraso = await _esperar_hasta(inicio + posicion / rps)
            async with semaforo:
                t0 = time.perf_counter()
                try:
                    respuesta = await cliente.request(
                        spec["metodo"],
                        spec["ruta"],
                        headers=spec["headers"],
                        json=spec.get("json"),
                    )
                    estado = respuesta.status_code
                    error = None
                    cuerpo = None
                    if estado >= 400:
                        cuerpo = respuesta.text[:300]
                except Exception as exc:  # noqa: BLE001 - se registra y sigue
                    estado = 0
                    error = f"{type(exc).__name__}: {exc}"
                    cuerpo = None
                latencia_ms = (time.perf_counter() - t0) * 1000
                resultados.append(
                    {
                        "tipo": spec["tipo"],
                        "plantilla": spec["plantilla"],
                        "estado": estado,
                        "latenciaMs": latencia_ms,
                        "atrasoArranqueMs": atraso,
                        "error": error,
                        "cuerpo": cuerpo,
                    }
                )

        await asyncio.gather(
            *(una(posicion, spec) for posicion, spec in enumerate(peticiones))
        )

    fin = time.perf_counter()
    duracion_real = fin - inicio
    estados = Counter(item["estado"] for item in resultados)
    transportes = sum(1 for item in resultados if item["estado"] == 0)
    exitos = sum(1 for item in resultados if 200 <= item["estado"] < 300)
    errores_4xx = sum(1 for item in resultados if 400 <= item["estado"] < 500)
    errores_5xx = sum(1 for item in resultados if 500 <= item["estado"] < 600)
    total_real = len(resultados)

    por_endpoint: dict[str, dict[str, Any]] = {}
    for item in resultados:
        clave = f"{item['tipo'].upper()} {item['plantilla']}"
        bucket = por_endpoint.setdefault(
            clave,
            {
                "tipo": item["tipo"],
                "plantilla": item["plantilla"],
                "estados": Counter(),
                "latencias": [],
            },
        )
        bucket["estados"][item["estado"]] += 1
        bucket["latencias"].append(item["latenciaMs"])

    endpoints: dict[str, dict[str, Any]] = {}
    for clave, bucket in sorted(por_endpoint.items()):
        resumen = _resumen_latencias(bucket["latencias"])
        resumen["estados"] = {
            str(estado): cantidad
            for estado, cantidad in sorted(bucket["estados"].items())
        }
        resumen["errores5xx"] = sum(
            cantidad
            for estado, cantidad in bucket["estados"].items()
            if 500 <= estado < 600
        )
        endpoints[clave] = resumen

    global_resumen = _resumen_latencias(
        [item["latenciaMs"] for item in resultados]
    )
    global_resumen["estados"] = {
        str(estado): cantidad for estado, cantidad in sorted(estados.items())
    }
    tasa_5xx = errores_5xx / total_real if total_real else 0.0
    rps_alcanzado = total_real / duracion_real if duracion_real else 0.0
    sostenido = rps_alcanzado >= 0.95 * rps and tasa_5xx <= 0.005

    return {
        "inicio": datetime.now(UTC).isoformat(),
        "baseUrl": base_url,
        "configuracion": {
            "rpsObjetivo": rps,
            "duracionObjetivoS": duracion,
            "peticiones": total,
            "mezclaConfirmacion": confirm_ratio,
            "mezclaLectura": round(1 - confirm_ratio, 4),
            "maxInFlight": max_in_flight,
            "timeoutS": timeout,
            "semilla": semilla,
            "manifest": str(manifest_path),
        },
        "dataset": {
            "esal": len(manifest["organizaciones"]),
            "convenios": sum(
                len(org["convenios"]) for org in manifest["organizaciones"]
            ),
            "gastos": sum(
                len(conv["gastos"])
                for org in manifest["organizaciones"]
                for conv in org["convenios"]
            ),
        },
        "resultadoGlobal": {
            **global_resumen,
            "completadas": total_real,
            "exitosas": exitos,
            "errores4xx": errores_4xx,
            "errores5xx": errores_5xx,
            "erroresTransporte": transportes,
            "tasa5xx": round(tasa_5xx, 6),
            "duracionRealS": round(duracion_real, 3),
            "rpsAlcanzado": round(rps_alcanzado, 3),
            "objetivoSostenido": sostenido,
            "atrasoArranqueP95Ms": percentil(
                [item["atrasoArranqueMs"] for item in resultados], 0.95
            ),
        },
        "porEndpoint": endpoints,
        "muestras": [
            {
                "tipo": item["tipo"],
                "plantilla": item["plantilla"],
                "estado": item["estado"],
                "latenciaMs": round(item["latenciaMs"], 2),
                "atrasoArranqueMs": round(item["atrasoArranqueMs"], 2),
                "error": item["error"],
            }
            for item in resultados
        ],
        "errores": [
            {
                "plantilla": item["plantilla"],
                "estado": item["estado"],
                "error": item["error"] or item["cuerpo"],
            }
            for item in resultados
            if item["estado"] == 0 or item["estado"] >= 500
        ][:50],
    }


def _markdown(resultado: dict[str, Any]) -> str:
    cfg = resultado["configuracion"]
    global_r = resultado["resultadoGlobal"]
    dataset = resultado["dataset"]
    lineas = [
        "# Prueba de carga NFR-01 / NFR-04 (C12)",
        "",
        f"**Fecha:** {resultado['inicio']}  ",
        f"**Base URL:** `{resultado['baseUrl']}`  ",
        f"**Comando base:** `scripts/load_test.py --rps {cfg['rpsObjetivo']} "
        f"--duration {cfg['duracionObjetivoS']}`",
        "",
        "## Configuración",
        "",
        "| Parámetro | Valor |",
        "| :--- | :--- |",
        f"| RPS objetivo | {cfg['rpsObjetivo']} |",
        f"| Duración objetivo | {cfg['duracionObjetivoS']} s |",
        f"| Peticiones programadas | {cfg['peticiones']} |",
        f"| Mezcla | {cfg['mezclaLectura'] * 100:.0f} % lectura / "
        f"{cfg['mezclaConfirmacion'] * 100:.0f} % confirmación |",
        f"| Máx. en vuelo | {cfg['maxInFlight']} |",
        f"| Dataset | {dataset['esal']} ESAL, {dataset['convenios']} "
        f"Convenios, {dataset['gastos']} Gastos |",
        "",
        "## Resultado global",
        "",
        "| Métrica | Resultado |",
        "| :--- | ---: |",
        f"| Completadas | {global_r['completadas']} |",
        f"| Exitosas 2xx | {global_r['exitosas']} |",
        f"| Errores 4xx | {global_r['errores4xx']} |",
        f"| Errores 5xx | {global_r['errores5xx']} |",
        f"| Errores de transporte | {global_r['erroresTransporte']} |",
        f"| Tasa 5xx | {global_r['tasa5xx'] * 100:.3f} % |",
        f"| Duración real | {global_r['duracionRealS']:.2f} s |",
        f"| RPS alcanzado | {global_r['rpsAlcanzado']:.2f} |",
        f"| P50 | {global_r['p50Ms']} ms |",
        f"| P95 | {global_r['p95Ms']} ms |",
        f"| P99 | {global_r['p99Ms']} ms |",
        f"| Máximo | {global_r['maxMs']} ms |",
        f"| Objetivo sostenido | {'sí' if global_r['objetivoSostenido'] else 'no'} |",
        "",
        "## Percentiles por endpoint",
        "",
        "| Endpoint | n | 2xx | 4xx | 5xx | P50 ms | P95 ms | P99 ms | Máx. ms |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for nombre, datos in resultado["porEndpoint"].items():
        estados = datos["estados"]
        exitos = sum(
            cantidad
            for estado, cantidad in estados.items()
            if estado.startswith("2")
        )
        cuatro = sum(
            cantidad
            for estado, cantidad in estados.items()
            if estado.startswith("4")
        )
        cinco = sum(
            cantidad
            for estado, cantidad in estados.items()
            if estado.startswith("5")
        )
        lineas.append(
            f"| `{nombre}` | {datos['muestras']} | {exitos} | {cuatro} | "
            f"{cinco} | {datos['p50Ms']} | {datos['p95Ms']} | "
            f"{datos['p99Ms']} | {datos['maxMs']} |"
        )
    lineas.extend(
        [
            "",
            "## Veredicto",
            "",
            (
                "El objetivo de RPS se sostuvo y la tasa 5xx está dentro del "
                "0,5 %."
                if global_r["objetivoSostenido"]
                else "El objetivo de RPS no se sostuvo con esta configuración. "
                "Se debe bajar la tasa y registrar el máximo real antes de "
                "declarar NFR-01/NFR-04 cumplidos."
            ),
            "",
            "Los errores 5xx y de transporte se listan en el JSON. Los 4xx de "
            "confirmación no son 5xx, pero se reportan para no ocultar "
            "rechazos de negocio.",
            "",
        ]
    )
    return "\n".join(lineas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--rps", type=float, default=20.0)
    parser.add_argument("--duration", type=float, default=60.0)
    parser.add_argument("--confirm-ratio", type=float, default=0.05)
    parser.add_argument("--max-in-flight", type=int, default=200)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--seed", type=int, default=20261207)
    parser.add_argument(
        "--manifest", type=Path, default=_MANIFIESTO_POR_DEFECTO
    )
    parser.add_argument("--json-out", type=Path, default=_JSON_POR_DEFECTO)
    parser.add_argument("--md-out", type=Path, default=_MD_POR_DEFECTO)
    args = parser.parse_args()

    if args.rps <= 0 or args.duration <= 0:
        parser.error("--rps y --duration deben ser positivos")
    if not 0 <= args.confirm_ratio <= 1:
        parser.error("--confirm-ratio debe estar entre 0 y 1")
    if args.max_in_flight < 1:
        parser.error("--max-in-flight debe ser positivo")
    if not args.manifest.exists():
        parser.error(
            f"No existe {args.manifest}. Ejecuta scripts/seed_carga.py --reset"
        )

    resultado = asyncio.run(
        ejecutar(
            base_url=args.base_url.rstrip("/"),
            rps=args.rps,
            duracion=args.duration,
            confirm_ratio=args.confirm_ratio,
            max_in_flight=args.max_in_flight,
            timeout=args.timeout,
            semilla=args.seed,
            manifest_path=args.manifest,
        )
    )
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    args.md_out.parent.mkdir(parents=True, exist_ok=True)
    args.md_out.write_text(_markdown(resultado), encoding="utf-8")

    resumen = {
        "rpsObjetivo": resultado["configuracion"]["rpsObjetivo"],
        "rpsAlcanzado": resultado["resultadoGlobal"]["rpsAlcanzado"],
        "p50Ms": resultado["resultadoGlobal"]["p50Ms"],
        "p95Ms": resultado["resultadoGlobal"]["p95Ms"],
        "p99Ms": resultado["resultadoGlobal"]["p99Ms"],
        "tasa5xx": resultado["resultadoGlobal"]["tasa5xx"],
        "completadas": resultado["resultadoGlobal"]["completadas"],
        "objetivoSostenido": resultado["resultadoGlobal"]["objetivoSostenido"],
        "json": _ruta_visible(args.json_out),
        "markdown": _ruta_visible(args.md_out),
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
