"""test-quality-guard — Skill de calidad de pruebas generadas por IA (SK-01..SK-04).

Verificador determinista, sin IA y sin red, que evalúa la calidad de las
PRUEBAS del repositorio en tres dimensiones (specs/010, punto 4 del curso:
"generación de pruebas de casos borde, evaluación de calidad con rúbricas"):

- ``pruebas_enganosas``: reutiliza ``evals/graders/heuristica_pruebas.py``
  (mismo detector que alimenta al LLM-as-a-Judge del spec 008).
- ``trazabilidad_requisitos``: reutiliza el parsing de marcadores
  ``rf()/nfr()/seg()`` de ``skills/bdd-pytest-sync`` (política E2-04/EV-02/
  SEG-05). Solo aplica dentro de ``tests/``: los artefactos candidatos del
  Golden Dataset no son pruebas del repo.
- ``casos_borde``: heurística determinista documentada — proporción de
  pruebas con camino negativo (``pytest.raises``); calificación 1-5 mapeada
  desde ``evals/graders/rubrica.yaml`` (dimensión ``cobertura_casos_borde``).

Las dimensiones ``calidad_codigo`` y ``legibilidad`` de la rúbrica NO las emite
esta Skill: siguen siendo del LLM-as-a-Judge (EV-08).

Uso:

    .venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py
    .venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py \
        evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py
    .venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py --json

Exit codes: 0 si las dimensiones aplicables pasan; 1 si alguna falla; 2 si no
se puede ejecutar. Nunca Pass por omisión (SK-02).
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from datetime import date
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[3]
GRADERS = RAIZ / "evals" / "graders"
BDD_SYNC = RAIZ / "skills" / "bdd-pytest-sync" / "scripts"
REQUIREMENTS = RAIZ / "docs" / "specs" / "sdd" / "requirements.yaml"

sys.path.insert(0, str(GRADERS))
sys.path.insert(0, str(BDD_SYNC))

from bdd_pytest_sync import cargar_ids_seguridad, cargar_pruebas  # noqa: E402
from heuristica_pruebas import analizar  # noqa: E402

# Umbral Pass de la dimensión casos_borde (contrato de la Skill): proporción
# de pruebas con camino negativo sobre el árbol auditado. Calibrado contra el
# árbol real (67/184 = 0,364 en el Entregable 3); 0,10 es el mínimo aceptado.
UMBRAL_CASOS_BORDE = 0.10
MINIMO_MUESTRA_CASOS_BORDE = 10  # menos funciones: la dimensión es no_aplica


def _archivos_de_prueba(ruta: Path) -> list[Path]:
    """Resuelve la entrada a la lista de archivos test_*.py a auditar."""

    if ruta.is_file():
        return [ruta] if ruta.name.startswith("test_") else []
    if ruta.is_dir():
        return sorted(ruta.rglob("test_*.py"))
    return []


def _dimension_enganosos(archivos: list[Path]) -> dict:
    """Dimensión pruebas_enganosas: el detector del spec 008, archivo a archivo."""

    hallazgos: list[dict] = []
    errores: list[str] = []
    for archivo in archivos:
        try:
            reporte = analizar(archivo)
        except SyntaxError as exc:
            errores.append(f"{archivo}: no compila: {exc}")
            continue
        for hallazgo in reporte["hallazgos"]:
            hallazgos.append(
                {
                    "archivo": str(archivo),
                    "linea": hallazgo["linea"],
                    "tipo": hallazgo["tipo"],
                    "detalle": hallazgo["detalle"],
                }
            )
    veredicto = "fail" if (hallazgos or errores) else "pass"
    if errores:
        veredicto = "error"
    # Escala de rubrica.yaml::pruebas_enganosas: 1 = engaño detectado;
    # 4 = aserciones significativas (el 5 requiere juicio del LLM-as-a-Judge).
    calificacion = 1 if (hallazgos or errores) else 4
    return {
        "nombre": "pruebas_enganosas",
        "veredicto": veredicto,
        "calificacion": calificacion,
        "hallazgos": hallazgos,
        "errores": errores,
    }


def _ids_validos() -> set[str]:
    """Ids RF/NFR (requirements.yaml) + SEG (spec 009): trazabilidad válida."""

    documento = yaml.safe_load(REQUIREMENTS.read_text(encoding="utf-8"))
    ids = {r["id"] for r in documento["requisitos_funcionales"]}
    ids |= {r["id"] for r in documento["requisitos_no_funcionales"]}
    ids |= cargar_ids_seguridad(RAIZ)
    return ids


def _dimension_trazabilidad(
    ruta: Path, archivos: list[Path]
) -> dict:
    """Dimensión trazabilidad_requisitos: política E2-04 (solo en tests/)."""

    try:
        ruta_relativa = ruta.resolve().relative_to(RAIZ)
    except ValueError:
        ruta_relativa = None

    aplica = (
        ruta_relativa is not None
        and (ruta_relativa == Path("tests") or "tests" in ruta_relativa.parts)
        and ruta.exists()
    )
    if not aplica:
        return {
            "nombre": "trazabilidad_requisitos",
            "veredicto": "no_aplica",
            "calificacion": None,
            "hallazgos": [],
            "nota": (
                "la política E2-04 aplica al árbol de pruebas del repositorio "
                "(tests/); los artefactos candidatos del Golden Dataset no "
                "declaran requisito"
            ),
        }

    directorio = ruta if ruta.is_dir() else ruta.parent
    pruebas, errores_sintaxis = cargar_pruebas(directorio, RAIZ)
    if ruta.is_file():
        objetivo = ruta.resolve()
        pruebas = [
            p for p in pruebas if (RAIZ / p["archivo"]).resolve() == objetivo
        ]

    ids_validos = _ids_validos()
    huerfanas: list[dict] = []
    for prueba in pruebas:
        if ids_validos & set(prueba["requisitos"]):
            continue
        if not prueba["requisitos"]:
            motivo = "sin marcador de requisito"
        else:
            motivo = "requisito inexistente: " + ", ".join(
                r for r in prueba["requisitos"] if r not in ids_validos
            )
        huerfanas.append(
            {"prueba": prueba["id"], "linea": prueba["linea"], "motivo": motivo}
        )

    veredicto = "fail" if (huerfanas or errores_sintaxis) else "pass"
    if errores_sintaxis:
        veredicto = "error"
    return {
        "nombre": "trazabilidad_requisitos",
        "veredicto": veredicto,
        "calificacion": None,  # binaria por política E2-04, no gradual
        "pruebas_evaluadas": len(pruebas),
        "huerfanas": huerfanas,
        "errores": errores_sintaxis,
    }


def _funciones_test(arbol: ast.Module) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    """Funciones test_* del módulo, incluidos métodos de clases Test*."""

    funciones: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if nodo.name.startswith("test_"):
                funciones.append(nodo)
        elif isinstance(nodo, ast.ClassDef) and nodo.name.startswith("Test"):
            for hijo in nodo.body:
                if isinstance(hijo, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if hijo.name.startswith("test_"):
                        funciones.append(hijo)
    return funciones


def _tiene_camino_negativo(funcion: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    """``pytest.raises``/``warns`` dentro de la prueba (caminos negativos)."""

    for nodo in ast.walk(funcion):
        if isinstance(nodo, ast.With):
            for item in nodo.items:
                expr = item.context_expr
                if (
                    isinstance(expr, ast.Call)
                    and isinstance(expr.func, ast.Attribute)
                    and expr.func.attr in ("raises", "warns")
                ):
                    return True
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute):
            if nodo.func.attr == "raises":
                return True
    return False


def _dimension_casos_borde(archivos: list[Path]) -> dict:
    """Dimensión casos_borde: heurística determinista de caminos negativos.

    Mide la proporción de funciones ``test_*`` con camino negativo
    (``pytest.raises``) y la mapea a la escala de
    ``rubrica.yaml::cobertura_casos_borde``. Con menos de
    ``MINIMO_MUESTRA_CASOS_BORDE`` funciones la dimensión es ``no_aplica``
    (muestra insuficiente): la pertinencia de los casos borde al dominio la
    juzga el LLM-as-a-Judge con la misma rúbrica (EV-08).
    """

    total = 0
    con_negativos = 0
    con_parametrizaciones = 0
    errores: list[str] = []
    for archivo in archivos:
        try:
            arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            errores.append(f"{archivo}: no compila: {exc}")
            continue
        for funcion in _funciones_test(arbol):
            total += 1
            if _tiene_camino_negativo(funcion):
                con_negativos += 1
            if any(
                isinstance(d, ast.Call)
                and isinstance(d.func, ast.Attribute)
                and d.func.attr == "parametrize"
                for d in funcion.decorator_list
            ):
                con_parametrizaciones += 1

    if errores:
        return {
            "nombre": "casos_borde",
            "veredicto": "error",
            "calificacion": None,
            "errores": errores,
        }
    if total < MINIMO_MUESTRA_CASOS_BORDE:
        return {
            "nombre": "casos_borde",
            "veredicto": "no_aplica",
            "calificacion": None,
            "funciones_test": total,
            "con_camino_negativo": con_negativos,
            "nota": (
                f"muestra insuficiente ({total} < "
                f"{MINIMO_MUESTRA_CASOS_BORDE} funciones test); la pertinencia "
                "de los casos borde la juzga el LLM-as-a-Judge"
            ),
        }

    proporcion = con_negativos / total
    if proporcion >= 0.30:
        calificacion = 5
    elif proporcion >= 0.20:
        calificacion = 4
    elif proporcion >= UMBRAL_CASOS_BORDE:
        calificacion = 3
    elif proporcion > 0:
        calificacion = 2
    else:
        calificacion = 1
    return {
        "nombre": "casos_borde",
        "veredicto": "pass" if proporcion >= UMBRAL_CASOS_BORDE else "fail",
        "calificacion": calificacion,
        "funciones_test": total,
        "con_camino_negativo": con_negativos,
        "con_parametrizaciones": con_parametrizaciones,
        "proporcion_camino_negativo": round(proporcion, 4),
        "umbral": UMBRAL_CASOS_BORDE,
    }


def auditar(ruta: Path) -> dict:
    """Ejecuta las tres dimensiones y devuelve el reporte estructurado."""

    archivos = _archivos_de_prueba(ruta)
    if not archivos:
        raise FileNotFoundError(f"no hay archivos test_*.py en {ruta}")

    dimensiones = [
        _dimension_enganosos(archivos),
        _dimension_trazabilidad(ruta, archivos),
        _dimension_casos_borde(archivos),
    ]
    aplicables = [d for d in dimensiones if d["veredicto"] != "no_aplica"]
    if any(d["veredicto"] == "error" for d in dimensiones):
        resultado = "error"
    elif any(d["veredicto"] == "fail" for d in aplicables):
        resultado = "fail"
    elif aplicables:
        resultado = "pass"
    else:
        resultado = "error"  # sin dimensiones aplicables no hay veredicto

    return {
        "skill": "test-quality-guard",
        "raiz": str(ruta),
        "archivos": len(archivos),
        "dimensiones": dimensiones,
        "resultado": resultado,
        "fecha": date.today().isoformat(),
    }


def _imprimir(reporte: dict) -> None:
    print(f"test-quality-guard — {reporte['raiz']}")
    print(f"archivos de prueba: {reporte['archivos']}")
    for dimension in reporte["dimensiones"]:
        veredicto = dimension["veredicto"].upper()
        calificacion = dimension.get("calificacion")
        nota = f" | rúbrica 1-5: {calificacion}" if calificacion else ""
        print(f"  [{veredicto}] {dimension['nombre']}{nota}")
        for hallazgo in dimension.get("hallazgos", []):
            linea = hallazgo.get("linea") or "-"
            print(
                f"      {hallazgo['tipo']} {hallazgo['archivo']}:{linea} "
                f"— {hallazgo['detalle']}"
            )
        for huerfana in dimension.get("huerfanas", []):
            print(
                f"      huérfana {huerfana['prueba']}:{huerfana['linea']} "
                f"— {huerfana['motivo']}"
            )
        for error in dimension.get("errores", []):
            print(f"      ERROR {error}")
        if "nota" in dimension:
            print(f"      nota: {dimension['nota']}")
        if "proporcion_camino_negativo" in dimension:
            print(
                "      camino negativo: "
                f"{dimension['con_camino_negativo']}/{dimension['funciones_test']}"
                f" = {dimension['proporcion_camino_negativo']:.1%} "
                f"(umbral {dimension['umbral']:.0%})"
            )
    if reporte["resultado"] == "pass":
        print("OK: calidad de pruebas (todas las dimensiones aplicables en Pass).")
    else:
        print(f"RESULTADO: {reporte['resultado'].upper()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "ruta",
        nargs="?",
        type=Path,
        default=RAIZ / "tests",
        help="archivo o directorio de pruebas (por defecto tests/)",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    ruta: Path = args.ruta
    if not ruta.exists():
        print(f"ERROR: no existe {ruta}")
        return 2
    try:
        reporte = auditar(ruta)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}")
        return 2

    if args.json:
        print(json.dumps(reporte, ensure_ascii=False, indent=2))
    else:
        _imprimir(reporte)
    if reporte["resultado"] == "pass":
        return 0
    return 1 if reporte["resultado"] == "fail" else 2


if __name__ == "__main__":
    raise SystemExit(main())
