"""Pipeline de evals del Entregable 3 (EV-10, EV-11, EV-12).

Comando único que evalúa los artefactos generados por IA contra el Golden
Dataset con los dos graders (determinista y LLM-as-a-Judge) y produce el
reporte versionado de la corrida.

Códigos de salida (contracts/pipeline-cli.md):

- ``0``: todas las tareas evaluadas terminaron Pass en ambos graders
  (en ``--juego-control``: los veredictos coinciden con los esperados).
- ``1``: al menos un veredicto Fail (bloquea la integración, EV-12).
- ``2``: error de ejecución: dataset inválido, tarea inexistente o un grader
  que no pudo correr (nunca Pass por omisión, EV-07).

Uso:

    .venv/bin/python evals/run_pipeline.py --juego-control
    .venv/bin/python evals/run_pipeline.py --dataset
    .venv/bin/python evals/run_pipeline.py --tarea T-rn-01-tope-rubro-cero
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
GOLDEN = RAIZ / "evals" / "golden"
sys.path.insert(0, str(RAIZ / "evals" / "graders"))

from grader_determinista import verificar_repo, verificar_tarea  # noqa: E402
from llm_judge import juzgar_tarea  # noqa: E402
from validador_dataset import main as validar_dataset  # noqa: E402

CONTROLES = ("T-CTRL-01", "T-CTRL-02")


def _cargar_tareas() -> list[tuple[Path, dict]]:
    tareas: list[tuple[Path, dict]] = []
    for archivo in sorted(GOLDEN.rglob("T-*.yaml")):
        documento = yaml.safe_load(archivo.read_text(encoding="utf-8"))
        if isinstance(documento, dict) and documento.get("id"):
            tareas.append((archivo, documento))
    return tareas


def _con_artefacto(tarea: dict) -> bool:
    return bool((tarea.get("entrada") or {}).get("artefacto_candidato"))


def _cobertura_de_repo(veredicto_repo: dict) -> dict:
    """Extrae la cobertura total de la salida de pytest-cov (EV-01)."""

    for verificacion in veredicto_repo.get("detalle", []):
        if verificacion["nombre"] != "pruebas_pytest_cobertura_80":
            continue
        coincidencia = re.search(
            r"TOTAL\s+\d+\s+\d+\s+([\d.]+)%", verificacion["salida"]
        )
        if coincidencia:
            total = float(coincidencia.group(1))
            return {
                "lineas_total": round(total / 100, 4),
                "umbral": 0.80,
                "cumple": total >= 80.0,
            }
        return {
            "lineas_total": None,
            "umbral": 0.80,
            "cumple": False,
            "nota": "cobertura no extraída de la salida de pytest-cov",
        }
    return {"lineas_total": None, "umbral": 0.80, "cumple": False}


def _tasa_por_dimension(veredictos: list[dict]) -> dict:
    """Aprobación (puntaje >= 4) por dimensión de la rúbrica."""

    dimensiones: dict[str, list[bool]] = {}
    for veredicto in veredictos:
        for calificacion in veredicto.get("calificaciones", []):
            nombre = calificacion["dimension"]
            dimensiones.setdefault(nombre, []).append(
                calificacion["puntaje"] >= 4
            )
    return {
        nombre: round(sum(aprobadas) / len(aprobadas), 4)
        for nombre, aprobadas in dimensiones.items()
        if aprobadas
    }


def ejecutar_corrida(
    tareas: list[tuple[Path, dict]],
    *,
    con_repo: bool,
    con_juez: bool,
    modo_juez: str,
) -> tuple[list[dict], dict | None, list[str]]:
    """Evalúa las tareas y devuelve (veredictos, repo, errores)."""

    errores: list[str] = []
    veredictos: list[dict] = []
    veredicto_repo: dict | None = None

    if con_repo:
        veredicto_repo = verificar_repo()
        if veredicto_repo["resultado"] == "error":
            errores.append("verificación de repositorio con error")

    for archivo, tarea in tareas:
        if not _con_artefacto(tarea):
            continue
        determinista = verificar_tarea(archivo, tarea)
        veredictos.append(determinista)
        if determinista["resultado"] == "error":
            errores.append(f"{tarea['id']}: grader determinista con error")
        if con_juez:
            try:
                juez = juzgar_tarea(str(tarea["id"]), modo=modo_juez)
                veredictos.append(juez)
                if juez["resultado"] not in ("pass", "fail"):
                    errores.append(f"{tarea['id']}: juez con error")
            except Exception as exc:  # noqa: BLE001 - reporta, no aborta
                veredictos.append(
                    {
                        "tarea_id": str(tarea["id"]),
                        "grader": "llm_judge",
                        "modo": modo_juez,
                        "resultado": "error",
                        "detalle": [
                            {
                                "nombre": "juez",
                                "resultado": "error",
                                "salida": str(exc)[:1000],
                            }
                        ],
                        "fecha": datetime.now(UTC).date().isoformat(),
                    }
                )
                errores.append(f"{tarea['id']}: juez con error: {exc}")
    return veredictos, veredicto_repo, errores


def consolidar(
    veredictos: list[dict], veredicto_repo: dict | None
) -> dict:
    """Construye el reporte de la corrida (contracts/reporte.md)."""

    por_tarea: dict[str, list[dict]] = {}
    for veredicto in veredictos:
        por_tarea.setdefault(veredicto["tarea_id"], []).append(veredicto)

    def _resultado_tarea(id_tarea: str) -> str:
        resultados = [v["resultado"] for v in por_tarea.get(id_tarea, [])]
        if "error" in resultados:
            return "error"
        if "fail" in resultados:
            return "fail"
        return "pass" if resultados else "error"

    tareas_equipo = [
        id_tarea
        for id_tarea in por_tarea
        if id_tarea not in CONTROLES
    ]
    aprobadas = sum(
        1 for id_tarea in tareas_equipo if _resultado_tarea(id_tarea) == "pass"
    )
    evaluadas = len(tareas_equipo)

    por_grader: dict[str, dict[str, int]] = {}
    for veredicto in veredictos:
        grader = veredicto["grader"]
        por_grader.setdefault(grader, {"pass": 0, "total": 0})
        por_grader[grader]["total"] += 1
        if veredicto["resultado"] == "pass":
            por_grader[grader]["pass"] += 1

    return {
        "resumen": {
            "tareas_evaluadas": len(por_tarea),
            "pass": sum(
                1 for t in por_tarea if _resultado_tarea(t) == "pass"
            ),
            "fail": sum(
                1 for t in por_tarea if _resultado_tarea(t) == "fail"
            ),
            "error": sum(
                1 for t in por_tarea if _resultado_tarea(t) == "error"
            ),
            "tasa_aprobacion": (
                round(aprobadas / evaluadas, 4) if evaluadas else None
            ),
        },
        "tasa_aprobacion": {
            "por_tarea": {
                id_tarea: (
                    1.0 if _resultado_tarea(id_tarea) == "pass" else 0.0
                )
                for id_tarea in por_tarea
            },
            "por_grader": {
                grader: round(v["pass"] / v["total"], 4)
                for grader, v in por_grader.items()
            },
            "por_dimension": _tasa_por_dimension(veredictos),
        },
        "cobertura": (
            _cobertura_de_repo(veredicto_repo) if veredicto_repo else None
        ),
        "repo": veredicto_repo,
        "veredictos": veredictos,
    }


def _sin_duracion(reporte: dict) -> dict:
    """Copia el reporte sin `duracion_ms` (varía por corrida).

    La reproducibilidad contractual (EV-11) exige dos corridas idénticas
    salvo `corrida_id`/`fecha`: las duraciones son datos operativos y se
    dejan solo en la consola.
    """

    copia = json.loads(json.dumps(reporte, default=str))
    for veredicto in copia.get("veredictos", []):
        for verificacion in veredicto.get("detalle", []):
            verificacion.pop("duracion_ms", None)
    if copia.get("repo"):
        for verificacion in copia["repo"].get("detalle", []):
            verificacion.pop("duracion_ms", None)
    return copia


def escribir_reporte(
    reporte: dict, salida: Path, modo_juez: str
) -> tuple[Path, Path]:
    """Escribe el reporte JSON + resumen Markdown (EV-10)."""

    salida.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now(UTC).date().isoformat()
    corrida_id = f"{fecha}-{modo_juez}"
    reporte["corrida_id"] = corrida_id
    reporte["fecha"] = fecha
    reporte["modo"] = modo_juez

    ruta_json = salida / f"corrida-{corrida_id}.json"
    ruta_json.write_text(
        json.dumps(
            _sin_duracion(reporte), ensure_ascii=False, indent=2, default=str
        ),
        encoding="utf-8",
    )

    resumen = reporte["resumen"]
    lineas = [
        f"# Corrida de evals — {corrida_id}",
        "",
        f"- Tareas evaluadas: {resumen['tareas_evaluadas']}",
        f"- Pass: {resumen['pass']} · Fail: {resumen['fail']} · "
        f"Error: {resumen['error']}",
        f"- Tasa de aprobación (equipo, sin controles): "
        f"{resumen['tasa_aprobacion']}",
        "",
        "| Tarea | Determinista | Juez |",
        "| :--- | :--- | :--- |",
    ]
    por_tarea: dict[str, list[dict]] = {}
    for veredicto in reporte["veredictos"]:
        por_tarea.setdefault(veredicto["tarea_id"], []).append(veredicto)
    for id_tarea, veredictos in sorted(por_tarea.items()):
        por_grader = {v["grader"]: v["resultado"] for v in veredictos}
        lineas.append(
            f"| {id_tarea} | {por_grader.get('determinista', '—')} | "
            f"{por_grader.get('llm_judge', '—')} |"
        )
    if reporte.get("cobertura"):
        cobertura = reporte["cobertura"]
        lineas += [
            "",
            f"- Cobertura de lógica de negocio: "
            f"{cobertura['lineas_total']} (umbral {cobertura['umbral']})",
        ]
    if reporte.get("repo"):
        lineas += [
            "",
            "## Verificación de repositorio (grader determinista)",
            "",
            "| Verificación | Resultado |",
            "| :--- | :--- |",
        ]
        for verificacion in reporte["repo"]["detalle"]:
            lineas.append(
                f"| {verificacion['nombre']} | {verificacion['resultado']} |"
            )
    ruta_md = salida / f"corrida-{corrida_id}.md"
    ruta_md.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta_json, ruta_md


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--tarea", help="Evalúa solo la tarea indicada")
    grupo.add_argument("--dataset", action="store_true", help="Evalúa el dataset")
    grupo.add_argument(
        "--juego-control", action="store_true", help="Evalúa T-CTRL-01/02"
    )
    parser.add_argument(
        "--juez", choices=["auto", "real", "simulado"], default="auto"
    )
    parser.add_argument(
        "--solo-determinista",
        action="store_true",
        help="Omite el LLM-as-a-Judge",
    )
    parser.add_argument("--salida", type=Path, default=RAIZ / "evals" / "reports")
    args = parser.parse_args()

    if args.tarea is None and not args.dataset and not args.juego_control:
        args.dataset = True

    # EV-06: el dataset debe ser válido antes de evaluar (excepto --tarea).
    if args.dataset or args.juego_control:
        if validar_dataset() != 0:
            print("ERROR: el dataset no es válido (EV-06)")
            return 2

    tareas = _cargar_tareas()
    if args.tarea:
        seleccion = [(a, t) for a, t in tareas if t["id"] == args.tarea]
        if not seleccion:
            print(f"ERROR: no existe la tarea {args.tarea}")
            return 2
    elif args.juego_control:
        seleccion = [(a, t) for a, t in tareas if t["id"] in CONTROLES]
    else:
        seleccion = tareas

    modo_juez = (
        "simulado"
        if args.solo_determinista
        else (
            args.juez
            if args.juez != "auto"
            else (
                "real"
                if __import__("os").environ.get("GEMINI_API_KEY")
                else "simulado"
            )
        )
    )

    veredictos, veredicto_repo, errores = ejecutar_corrida(
        seleccion,
        con_repo=args.dataset or args.juego_control,
        con_juez=not args.solo_determinista,
        modo_juez=modo_juez,
    )
    if errores and not veredictos:
        for error in errores:
            print(f"ERROR: {error}")
        return 2

    reporte = consolidar(veredictos, veredicto_repo)
    ruta_json, ruta_md = escribir_reporte(reporte, args.salida, modo_juez)

    for veredicto in veredictos:
        print(
            f"{veredicto['tarea_id']}: {veredicto['resultado'].upper()} "
            f"({veredicto['grader']})"
        )
    try:
        reporte_visible = ruta_md.relative_to(RAIZ)
    except ValueError:
        reporte_visible = ruta_md
    print(f"\nReporte: {reporte_visible}")

    # Semántica de salida (contracts/pipeline-cli.md).
    if errores:
        return 2
    if args.juego_control:
        # El juego de control valida el pipeline: exit 0 si los veredictos
        # coinciden con los esperados de cada control.
        esperados = {
            t["id"]: t.get("esperado_veredicto", "pass")
            for _, t in seleccion
        }
        obtenidos: dict[str, str] = {}
        for veredicto in veredictos:
            previo = obtenidos.get(veredicto["tarea_id"])
            if veredicto["resultado"] == "fail" or previo is None:
                obtenidos[veredicto["tarea_id"]] = veredicto["resultado"]
        coinciden = all(
            obtenidos.get(id_tarea) == esperado
            for id_tarea, esperado in esperados.items()
        )
        return 0 if coinciden else 1
    resultados = {
        v["resultado"] for v in veredictos if v["tarea_id"] not in CONTROLES
    }
    return 0 if resultados == {"pass"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
