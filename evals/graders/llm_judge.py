"""LLM-as-a-Judge sobre una tarea dorada (EV-08).

Carga la rúbrica versionada, arma la entrada del juez con la tarea, el
artefacto candidato y la salida del detector determinista de pruebas
engañosas, invoca el adaptador (real o simulado) y emite un VeredictoGrader
según ``data-model.md``.

Uso:

    .venv/bin/python evals/graders/llm_judge.py --tarea T-CTRL-01 [--modo auto]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adaptador_juez import EntradaJuicio, JuezError, juzgar  # noqa: E402
from heuristica_pruebas import analizar  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
GOLDEN = RAIZ / "evals" / "golden"
RUBRICA = Path(__file__).resolve().parent / "rubrica.yaml"


def cargar_tarea(tarea_id: str) -> tuple[Path, dict]:
    """Localiza y carga el YAML de la tarea por su id."""

    for archivo in sorted(GOLDEN.rglob("T-*.yaml")):
        documento = yaml.safe_load(archivo.read_text(encoding="utf-8"))
        if isinstance(documento, dict) and documento.get("id") == tarea_id:
            return archivo, documento
    raise FileNotFoundError(f"No existe la tarea {tarea_id} en {GOLDEN}")


def ruta_artefacto(archivo_tarea: Path, tarea: dict) -> Path:
    """Resuelve el artefacto candidato de la tarea."""

    candidato = (tarea.get("entrada") or {}).get("artefacto_candidato")
    if not candidato:
        raise FileNotFoundError(
            f"La tarea {tarea['id']} no declara artefacto_candidato"
        )
    ruta = (archivo_tarea.parent / candidato).resolve()
    if not ruta.exists():
        raise FileNotFoundError(f"El artefacto candidato no existe: {ruta}")
    return ruta


def _archivos_artefacto(artefacto: Path) -> list[Path]:
    """El artefacto es el candidato + sus pruebas hermanas.

    Un artefacto de código trae consigo las pruebas que lo demuestran: si el
    candidato es un módulo, se anexan los ``test_*.py`` de su mismo
    directorio; si es un directorio, se toman todos sus ``.py``. Si el
    candidato YA es un archivo de pruebas, se evalúa solo: sus "hermanos"
    del directorio serían pruebas de otros artefactos.
    """

    if artefacto.is_dir():
        return sorted(artefacto.rglob("*.py"))
    if artefacto.name.startswith("test_"):
        return [artefacto]
    archivos = [artefacto]
    for prueba in sorted(artefacto.parent.glob("test_*.py")):
        if prueba not in archivos:
            archivos.append(prueba)
    return archivos


def juzgar_tarea(
    tarea_id: str, *, modo: str = "auto"
) -> dict:
    """Ejecuta el juicio completo y devuelve el VeredictoGrader."""

    rubrica = yaml.safe_load(RUBRICA.read_text(encoding="utf-8"))
    archivo_tarea, tarea = cargar_tarea(tarea_id)
    artefacto = ruta_artefacto(archivo_tarea, tarea)
    archivos = _archivos_artefacto(artefacto)
    artefacto_texto = "\n\n".join(
        f"# --- {a.relative_to(RAIZ)} ---\n{a.read_text(encoding='utf-8')}"
        for a in archivos
    )

    hallazgos: list[dict] = []
    for archivo in archivos:
        if archivo.name.startswith("test_") or archivo == artefacto:
            hallazgos.extend(analizar(archivo)["hallazgos"])
    criterios = "\n".join(
        f"- {c.get('id')}: {c.get('enunciado')}" for c in tarea.get("criterios", [])
    )
    entrada = EntradaJuicio(
        tarea_id=str(tarea["id"]),
        enunciado=str(tarea.get("enunciado", "")),
        criterios=criterios,
        artefacto_ruta=str(artefacto.relative_to(RAIZ)),
        artefacto_texto=artefacto_texto,
        hallazgos_enganosos=hallazgos,
    )
    salida = juzgar(
        entrada, str(rubrica.get("instrucciones_juez", "")), modo=modo
    )

    return {
        "tarea_id": str(tarea["id"]),
        "grader": "llm_judge",
        "modo": "real" if modo == "real" else (
            "simulado" if modo == "simulado" else (
                "real" if _modo_efectivo() == "real" else "simulado"
            )
        ),
        "resultado": "pass" if salida["veredicto"] == "pass" else "fail",
        "detalle": [
            {
                "nombre": "heuristica_pruebas",
                "resultado": "fail" if hallazgos else "pass",
                "salida": json.dumps(hallazgos, ensure_ascii=False)[:4000],
            }
        ],
        "calificaciones": salida["calificaciones"],
        "razon": salida.get("razon", ""),
        "rubrica_version": str(rubrica.get("version", "?")),
        "fecha": datetime.now(UTC).date().isoformat(),
    }


def _modo_efectivo() -> str:
    import os

    return "real" if os.environ.get("GEMINI_API_KEY") else "simulado"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tarea", required=True)
    parser.add_argument("--modo", choices=["auto", "real", "simulado"], default="auto")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        veredicto = juzgar_tarea(args.tarea, modo=args.modo)
    except (FileNotFoundError, JuezError) as exc:
        print(f"ERROR: {exc}")
        return 2

    if args.json:
        print(json.dumps(veredicto, ensure_ascii=False, indent=2))
    else:
        print(
            f"{veredicto['tarea_id']}: {veredicto['resultado'].upper()} "
            f"(juez {veredicto['modo']}, rúbrica {veredicto['rubrica_version']})"
        )
        for calificacion in veredicto["calificaciones"]:
            print(
                f"  {calificacion['dimension']}: {calificacion['puntaje']}/5 — "
                f"{calificacion['justificacion']}"
            )
        print(f"  Razón: {veredicto['razon']}")
    return 0 if veredicto["resultado"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
