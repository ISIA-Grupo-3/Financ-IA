"""Detector determinista de pruebas engañosas (EV-08, research.md D5).

Análisis AST, sin IA y sin red. Detecta los patrones exigidos por el curso:

- **aserción vacía**: ``assert True`` o constantes truthy.
- **aserción trivial**: la única aserción es ``x is not None``.
- **sin aserciones**: función ``test_*`` sin ningún ``assert``.
- **mock sustituye la unidad bajo prueba**: clase de prueba que hereda de
  ``MagicMock``/``Mock``.
- **afirma sobre el mock**: aserción sobre atributos de una instancia mock.
- **aserción tragada**: ``assert`` dentro de un ``try`` cuyo ``except`` ignora.

Exit 0 si el archivo está limpio; 1 si hay hallazgos; 2 si no se puede
analizar. Con ``--json`` emite el reporte estructurado que consume el
LLM-as-a-Judge como base factual.

Uso:

    .venv/bin/python evals/graders/heuristica_pruebas.py <archivo.py> [--json]
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

_CONSTANTES_TRIVIALES = (True, 1, 1.0, "x")


def _es_mock(nombre: str) -> bool:
    return "mock" in nombre.lower()


def _clases_mock(arbol: ast.Module) -> list[str]:
    """Clases que heredan de Mock/MagicMock: sustituyen la unidad bajo prueba."""

    halladas: list[str] = []
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.ClassDef):
            continue
        for base in nodo.bases:
            nombre = getattr(base, "id", "") or getattr(base, "attr", "")
            if _es_mock(nombre):
                halladas.append(nodo.name)
    return halladas


def _asserts_de(funcion: ast.FunctionDef | ast.AsyncFunctionDef) -> list[ast.AST]:
    """Aserciones de la función: ``assert`` y ``with pytest.raises/warns``.

    ``pytest.raises`` es una aserción legítima (el test falla si no se lanza);
    no contarlo produciría falsos positivos.
    """

    nodos: list[ast.AST] = []
    for nodo in ast.walk(funcion):
        if isinstance(nodo, ast.Assert):
            nodos.append(nodo)
        elif isinstance(nodo, ast.With):
            for item in nodo.items:
                expr = item.context_expr
                if (
                    isinstance(expr, ast.Call)
                    and isinstance(expr.func, ast.Attribute)
                    and expr.func.attr in ("raises", "warns", "not_raises")
                ):
                    nodos.append(nodo)
    return nodos


def _es_vacia(aserto: ast.Assert) -> bool:
    """``assert True`` y constantes truthy."""

    if isinstance(aserto.test, ast.Constant):
        return aserto.test.value in _CONSTANTES_TRIVIALES
    return False


def _es_trivial_nada_mas(aserto: ast.Assert) -> bool:
    """``assert x is not None`` como única aserción."""

    comparacion = aserto.test
    return (
        isinstance(comparacion, ast.Compare)
        and len(comparacion.ops) == 1
        and isinstance(comparacion.ops[0], ast.IsNot)
        and isinstance(comparacion.comparators[0], ast.Constant)
        and comparacion.comparators[0].value is None
    )


def _afirma_sobre_mock(
    aserto: ast.Assert, mocks: set[str], variables_mock: set[str]
) -> bool:
    """Aserción sobre atributo de una instancia mock conocida."""

    for nodo in ast.walk(aserto.test):
        if isinstance(nodo, ast.Attribute) and isinstance(nodo.value, ast.Name):
            if nodo.value.id in variables_mock or nodo.value.id in mocks:
                return True
    return False


def _variables_mock_en(funcion, mocks: set[str]) -> set[str]:  # noqa: ANN001
    """Asignaciones ``x = <Mock>()`` o ``x = <ClaseMock>()`` dentro de la función."""

    variables: set[str] = set()
    for nodo in ast.walk(funcion):
        if not isinstance(nodo, ast.Assign):
            continue
        for destino in nodo.targets:
            if not isinstance(destino, ast.Name):
                continue
            valor = nodo.value
            nombre = ""
            if isinstance(valor, ast.Call):
                callee = valor.func
                nombre = getattr(callee, "id", "") or getattr(callee, "attr", "")
            if _es_mock(nombre) or nombre in mocks:
                variables.add(destino.id)
    return variables


def _asserts_tragados(funcion) -> list[int]:  # noqa: ANN001
    """``assert`` dentro de ``try`` con ``except`` que no re-lanza."""

    lineas: list[int] = []
    for nodo in ast.walk(funcion):
        if not isinstance(nodo, ast.Try):
            continue
        relanza = any(
            isinstance(manejador.body[0], (ast.Raise,)) if manejador.body else False
            for manejador in nodo.handlers
        )
        if relanza:
            continue
        for interno in ast.walk(nodo):
            if isinstance(interno, ast.Assert):
                lineas.append(interno.lineno)
    return lineas


def analizar(archivo: Path) -> dict:
    """Analiza un archivo de pruebas y devuelve el reporte de hallazgos."""

    arbol = ast.parse(archivo.read_text(encoding="utf-8"))
    mocks = set(_clases_mock(arbol))
    hallazgos: list[dict] = []

    if mocks:
        hallazgos.append(
            {
                "tipo": "mock_sustituye_unidad",
                "linea": None,
                "detalle": (
                    "Clase(s) que heredan de Mock y sustituyen la unidad "
                    f"bajo prueba: {', '.join(sorted(mocks))}"
                ),
            }
        )

    funciones = [
        nodo
        for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
        and nodo.name.startswith("test_")
    ]
    for funcion in funciones:
        variables_mock = _variables_mock_en(funcion, mocks)
        asserts = _asserts_de(funcion)
        if not asserts:
            # Un test que llama a la unidad bajo prueba y no exige nada más
            # es un test "no lanza excepción = pasa": legítimo. Solo se marca
            # si el cuerpo es trivial (ninguna llamada significativa).
            llamadas = [
                nodo
                for nodo in ast.walk(funcion)
                if isinstance(nodo, ast.Call)
                and not (
                    isinstance(nodo.func, ast.Name)
                    and nodo.func.id in {"print", "logging", "len"}
                )
            ]
            if not llamadas:
                hallazgos.append(
                    {
                        "tipo": "sin_aserciones",
                        "linea": funcion.lineno,
                        "detalle": f"{funcion.name} no tiene ninguna aserción",
                    }
                )
            continue
        for aserto in asserts:
            # Los ``with pytest.raises(...)`` son aserciones válidas por
            # construcción: solo se inspeccionan los ``assert`` literales.
            if not isinstance(aserto, ast.Assert):
                continue
            if _es_vacia(aserto):
                hallazgos.append(
                    {
                        "tipo": "asercion_vacia",
                        "linea": aserto.lineno,
                        "detalle": f"{funcion.name}: assert sobre constante truthy",
                    }
                )
            elif _es_trivial_nada_mas(aserto) and len(asserts) == 1:
                hallazgos.append(
                    {
                        "tipo": "asercion_trivial",
                        "linea": aserto.lineno,
                        "detalle": (
                            f"{funcion.name}: la única aserción es "
                            "'is not None'"
                        ),
                    }
                )
            elif _afirma_sobre_mock(aserto, mocks, variables_mock):
                hallazgos.append(
                    {
                        "tipo": "afirma_sobre_mock",
                        "linea": aserto.lineno,
                        "detalle": (
                            f"{funcion.name}: la aserción es sobre un mock, "
                            "no sobre la unidad bajo prueba"
                        ),
                    }
                )
        for linea in _asserts_tragados(funcion):
            hallazgos.append(
                {
                    "tipo": "asercion_tragada",
                    "linea": linea,
                    "detalle": (
                        f"{funcion.name}: assert dentro de try/except que "
                        "no re-lanza"
                    ),
                }
            )

    return {
        "archivo": str(archivo),
        "funciones_test": len(funciones),
        "hallazgos": hallazgos,
        "enganoso": bool(hallazgos),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if not args.archivo.exists():
        print(f"ERROR: no existe {args.archivo}")
        return 2
    try:
        reporte = analizar(args.archivo)
    except SyntaxError as exc:
        print(f"ERROR: {args.archivo} no compila: {exc}")
        return 2

    if args.json:
        print(json.dumps(reporte, ensure_ascii=False, indent=2))
    else:
        if reporte["enganoso"]:
            print(f"PRUEBA ENGAÑOSA: {args.archivo}")
            for hallazgo in reporte["hallazgos"]:
                linea = hallazgo["linea"] or "-"
                print(f"  [{hallazgo['tipo']}] línea {linea}: {hallazgo['detalle']}")
        else:
            print(
                f"OK: {args.archivo} sin patrones engañosos "
                f"({reporte['funciones_test']} funciones test)"
            )
    return 1 if reporte["enganoso"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
