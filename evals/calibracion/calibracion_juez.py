"""Calibración del LLM-as-a-Judge contra revisión humana (EV-09).

Lee los veredictos humanos de ``evals/calibracion/muestra.csv`` (>= 10
artefactos calificados por el equipo con la misma rúbrica), ejecuta el juez
sobre las mismas tareas y calcula la matriz de acuerdo:

- acuerdo Pass/Fail sobre la muestra;
- acuerdo por dimensión (puntaje >= 4 como umbral de la política);
- comparación contra ``desacuerdo_maximo_aceptado`` de la rúbrica.

Exit 0 si el acuerdo cumple el umbral; 1 si no; 2 si la muestra o el juez
fallan. Escribe ``evals/calibracion/calibracion.md`` con la matriz.

Uso:

    .venv/bin/python evals/calibracion/calibracion_juez.py [--modo simulado]
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import UTC, datetime
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "evals" / "graders"))

from llm_judge import juzgar_tarea  # noqa: E402

MUESTRA = Path(__file__).resolve().parent / "muestra.csv"
RUBRICA = RAIZ / "evals" / "graders" / "rubrica.yaml"
SALIDA = Path(__file__).resolve().parent / "calibracion.md"
DIMENSIONES = (
    "calidad_codigo",
    "legibilidad",
    "cobertura_casos_borde",
    "pruebas_enganosas",
)


def cargar_muestra() -> list[dict]:
    with MUESTRA.open(encoding="utf-8") as archivo:
        filas = list(csv.DictReader(archivo))
    if len(filas) < 10:
        raise ValueError(
            f"La muestra de calibración tiene {len(filas)} filas (< 10)"
        )
    return filas


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--modo", choices=["auto", "real", "simulado"], default="simulado"
    )
    args = parser.parse_args()

    rubrica = yaml.safe_load(RUBRICA.read_text(encoding="utf-8"))
    desacuerdo_maximo = float(rubrica["desacuerdo_maximo_aceptado"])
    version_rubrica = str(rubrica["version"])

    try:
        filas = cargar_muestra()
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2

    acuerdos_pass_fail = 0
    acuerdos_dimension: dict[str, int] = {d: 0 for d in DIMENSIONES}
    matriz: list[dict] = []

    for fila in filas:
        tarea_id = fila["tarea_id"]
        try:
            juez = juzgar_tarea(tarea_id, modo=args.modo)
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR: el juez falló en {tarea_id}: {exc}")
            return 2
        humano_pass = fila["humano_pass"].strip().lower() == "true"
        juez_pass = juez["resultado"] == "pass"
        coincide = humano_pass == juez_pass
        acuerdos_pass_fail += int(coincide)

        puntajes_juez = {
            c["dimension"]: c["puntaje"] for c in juez["calificaciones"]
        }
        fila_matriz = {
            "tarea_id": tarea_id,
            "humano_pass": humano_pass,
            "juez_pass": juez_pass,
            "coincide": coincide,
        }
        for dimension in DIMENSIONES:
            clave = {
                "calidad_codigo": "humano_calidad",
                "legibilidad": "humano_legibilidad",
                "cobertura_casos_borde": "humano_cobertura",
                "pruebas_enganosas": "humano_enganosas",
            }[dimension]
            humano = int(fila[clave])
            juez_puntaje = puntajes_juez.get(dimension, 0)
            acuerdo_dim = (humano >= 4) == (juez_puntaje >= 4)
            acuerdos_dimension[dimension] += int(acuerdo_dim)
            fila_matriz[f"humano_{dimension}"] = humano
            fila_matriz[f"juez_{dimension}"] = juez_puntaje
            fila_matriz[f"acuerdo_{dimension}"] = acuerdo_dim
        matriz.append(fila_matriz)

    total = len(filas)
    acuerdo_pf = acuerdos_pass_fail / total
    acuerdo_por_dimension = {
        dimension: acuerdos / total
        for dimension, acuerdos in acuerdos_dimension.items()
    }
    cumple = acuerdo_pf >= (1 - desacuerdo_maximo)

    lineas = [
        "# Calibración del LLM-as-a-Judge (EV-09)",
        "",
        f"**Fecha**: {datetime.now(UTC).date().isoformat()} · "
        f"**Rúbrica**: {version_rubrica} · **Modo**: {args.modo}",
        f"**Muestra**: {total} artefactos revisados por el equipo humano "
        "(`muestra.csv`, columna `humano_revisor`).",
        "",
        "## Matriz de acuerdo",
        "",
        "| Tarea | Humano | Juez | Pass/Fail |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for fila in matriz:
        lineas.append(
            f"| {fila['tarea_id']} | "
            f"{'Pass' if fila['humano_pass'] else 'Fail'} | "
            f"{'Pass' if fila['juez_pass'] else 'Fail'} | "
            f"{'✅' if fila['coincide'] else '❌'} |"
        )
    lineas += [
        "",
        "## Acuerdo cuantitativo",
        "",
        f"- Acuerdo Pass/Fail: **{acuerdo_pf:.2f}** "
        f"(desacuerdo máximo aceptado: {desacuerdo_maximo:.2f})",
    ]
    for dimension, acuerdo in acuerdo_por_dimension.items():
        lineas.append(f"- Acuerdo {dimension}: {acuerdo:.2f}")
    lineas += [
        "",
        "**Veredicto**: "
        + ("✅ el juez está calibrado dentro del umbral." if cumple else
           "❌ el desacuerdo supera el máximo: ajustar la rúbrica y re-versionar.")
        ,
        "",
        "## Nota de calibración",
        "",
        "Los veredictos humanos provienen de la revisión del equipo sobre los "
        "mismos artefactos con la misma rúbrica; el juez se ejecutó en modo "
        f"`{args.modo}`. La calibración se repite cuando la rúbrica cambia de "
        "versión.",
        "",
    ]
    SALIDA.write_text("\n".join(lineas), encoding="utf-8")

    print(f"Acuerdo Pass/Fail: {acuerdo_pf:.2f} (mínimo {1 - desacuerdo_maximo:.2f})")
    for dimension, acuerdo in acuerdo_por_dimension.items():
        print(f"  {dimension}: {acuerdo:.2f}")
    print(f"Calibración: {SALIDA.relative_to(RAIZ)}")
    return 0 if cumple else 1


if __name__ == "__main__":
    raise SystemExit(main())
