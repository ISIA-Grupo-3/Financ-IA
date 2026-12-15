#!/usr/bin/env python3
"""bdd-pytest-sync — Mide la cobertura de escenarios Gherkin con pruebas pytest.

Lee ``docs/specs/features/*.feature`` y ``tests/**/test_*.py`` y responde tres
preguntas: qué escenarios Must no tienen prueba, qué pruebas son huérfanas y
qué requisitos con escenarios no tienen ninguna prueba. Genera la matriz
escenario -> prueba en ``evidence/e2/cobertura-bdd.md``.

La Skill no genera pruebas: solo mide y exige. La trazabilidad de una prueba se
declara con un marcador de requisito (``@pytest.mark.rf("RF-07")``, el mismo
texto en el docstring, o ``@pytest.mark.seg("SEG-xx")`` para las pruebas de
seguridad de ``tests/security/``) y, para cubrir un escenario concreto, con una
línea ``Escenario: <título exacto>`` en el docstring de la prueba.

Uso:
    bdd_pytest_sync.py [--root DIR] [--write] [--json] [--strict]

Código de salida: 0 si no hay brechas Must, 1 si ``--strict`` encuentra alguna,
2 si falta la especificación o una ruta no se puede leer.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path

import yaml

REQUISITO_TAG = re.compile(r"^@(RF|NFR)-\d{2}$")
AGG_TAG = re.compile(r"^@agg:(\S+)$")
BC_TAG = re.compile(r"^@bc:(\S+)$")
REQ_ID = re.compile(r"^(?:RF|NFR)-\d{2}$")
# Requisitos de seguridad del proceso (specs/009-seguridad-codigo-ia):
# trazabilidad válida para las pruebas de tests/security (SEG-05).
SEG_ID = re.compile(r"^SEG-\d{2}$")
SEG_EN_SPEC = re.compile(r"^-\s+\*\*(SEG-\d{2})\*\*", re.MULTILINE)
REQ_EN_DOCSTRING = re.compile(r"\b(?:RF|NFR)-\d{2}\b")
MARCADOR_EN_DOCSTRING = re.compile(
    r"""@?pytest\.mark\.(?:rf|nfr|seg)\(\s*['"]([^'"]+)['"]\s*\)"""
)
ESCENARIO_EN_DOCSTRING = re.compile(
    r"^\s*Escenario:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE
)
LINEA_ESCENARIO = re.compile(
    r"^(?:Escenario|Esquema del escenario):\s*(.+)$", re.IGNORECASE
)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def normalizar(texto: str) -> str:
    """Normaliza títulos para compararlos sin depender de tildes ni espacios."""
    descompuesto = unicodedata.normalize("NFKD", texto)
    sin_tildes = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sin_tildes).strip().casefold()


def _md(texto: str) -> str:
    return texto.replace("|", r"\|")


def _prueba_id(archivo: str, nombre: str) -> str:
    return f"{archivo}::{nombre}"


# ---------------------------------------------------------------------------
# Especificación Gherkin
# ---------------------------------------------------------------------------

def parse_feature(path: Path) -> list[dict]:
    """Devuelve los escenarios de un archivo .feature con sus etiquetas."""
    escenarios: list[dict] = []
    tags_pendientes: list[str] = []

    for numero, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        linea = raw.strip()
        if not linea or linea.startswith("#"):
            continue
        if linea.startswith("@"):
            tags_pendientes.extend(
                token for token in linea.split() if token.startswith("@")
            )
            continue
        coincidencia = LINEA_ESCENARIO.match(linea)
        if coincidencia:
            escenarios.append(
                {
                    "archivo": path.name,
                    "linea": numero,
                    "titulo": coincidencia.group(1).strip(),
                    "tags": list(tags_pendientes),
                }
            )
            tags_pendientes = []

    return escenarios


def cargar_escenarios(features_dir: Path, prioridades: dict[str, str]) -> list[dict]:
    escenarios: list[dict] = []
    for path in sorted(features_dir.glob("*.feature")):
        for escenario in parse_feature(path):
            requisitos = [
                tag[1:] for tag in escenario["tags"] if REQUISITO_TAG.match(tag)
            ]
            agregados = [
                AGG_TAG.match(tag).group(1)
                for tag in escenario["tags"]
                if AGG_TAG.match(tag)
            ]
            contextos = [
                BC_TAG.match(tag).group(1)
                for tag in escenario["tags"]
                if BC_TAG.match(tag)
            ]
            prioridad = "—"
            if "Must" in (prioridades.get(r, "—") for r in requisitos):
                prioridad = "Must"
            elif "Should" in (prioridades.get(r, "—") for r in requisitos):
                prioridad = "Should"
            escenario.update(
                {
                    "id": f"{path.name}:{escenario['linea']}",
                    "requisitos": requisitos,
                    "agregados": agregados,
                    "contextos": contextos,
                    "prioridad": prioridad,
                }
            )
            escenarios.append(escenario)
    return escenarios


# ---------------------------------------------------------------------------
# Pruebas pytest
# ---------------------------------------------------------------------------

def _valores_del_marcador(decorador: ast.AST) -> list[str]:
    if not isinstance(decorador, ast.Call):
        return []
    objetivo = decorador.func
    if not isinstance(objetivo, ast.Attribute) or objetivo.attr not in {
        "rf",
        "nfr",
        "seg",
    }:
        return []
    valores: list[str] = []
    for argumento in decorador.args:
        if isinstance(argumento, ast.Constant) and isinstance(argumento.value, str):
            valores.append(argumento.value)
    for palabra in decorador.keywords:
        valor = palabra.value
        if isinstance(valor, ast.Constant) and isinstance(valor.value, str):
            valores.append(valor.value)
    return [
        valor
        for valor in valores
        if REQ_ID.match(valor) or SEG_ID.match(valor)
    ]


def _requisitos_decoradores(decoradores: list[ast.expr]) -> list[str]:
    requisitos: list[str] = []
    for decorador in decoradores:
        requisitos.extend(_valores_del_marcador(decorador))
    return requisitos


def _valores_de_expresion(expresion: ast.AST) -> list[str]:
    if isinstance(expresion, (ast.List, ast.Tuple)):
        valores: list[str] = []
        for elemento in expresion.elts:
            valores.extend(_valores_de_expresion(elemento))
        return valores
    return _valores_del_marcador(expresion)


def _marcadores_pytestmark(cuerpo: list[ast.stmt]) -> list[str]:
    """Lee ``pytestmark`` de módulo o de clase, que aplica a todas sus pruebas."""
    valores: list[str] = []
    for nodo in cuerpo:
        if isinstance(nodo, ast.Assign):
            for objetivo in nodo.targets:
                if isinstance(objetivo, ast.Name) and objetivo.id == "pytestmark":
                    valores.extend(_valores_de_expresion(nodo.value))
    return valores


def _funciones_de_prueba(arbol: ast.Module):
    """Itera funciones test_* del módulo, incluidos métodos de clases Test*."""
    marcadores_modulo = _marcadores_pytestmark(arbol.body)
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if nodo.name.startswith("test_"):
                yield nodo, marcadores_modulo, []
        elif isinstance(nodo, ast.ClassDef) and nodo.name.startswith("Test"):
            marcadores_clase = [
                *marcadores_modulo,
                *_marcadores_pytestmark(nodo.body),
            ]
            for hijo in nodo.body:
                if isinstance(hijo, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if hijo.name.startswith("test_"):
                        yield hijo, marcadores_clase, nodo.decorator_list


def cargar_pruebas(tests_dir: Path, root: Path) -> tuple[list[dict], list[dict]]:
    pruebas: list[dict] = []
    errores_sintaxis: list[dict] = []

    for path in sorted(tests_dir.rglob("test_*.py")):
        relativo = path.relative_to(root).as_posix()
        try:
            arbol = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            errores_sintaxis.append(
                {"archivo": relativo, "linea": exc.lineno, "detalle": str(exc)}
            )
            continue

        for funcion, marcadores_heredados, decoradores_clase in (
            _funciones_de_prueba(arbol)
        ):
            docstring = ast.get_docstring(funcion, clean=False) or ""
            requisitos = [*marcadores_heredados]
            requisitos.extend(
                _requisitos_decoradores(
                    [*decoradores_clase, *funcion.decorator_list]
                )
            )
            requisitos.extend(REQ_EN_DOCSTRING.findall(docstring))
            requisitos.extend(MARCADOR_EN_DOCSTRING.findall(docstring))

            vistos: list[str] = []
            for requisito in requisitos:
                if requisito not in vistos:
                    vistos.append(requisito)

            pruebas.append(
                {
                    "id": _prueba_id(relativo, funcion.name),
                    "archivo": relativo,
                    "linea": funcion.lineno,
                    "nombre": funcion.name,
                    "requisitos": vistos,
                    "escenarios": ESCENARIO_EN_DOCSTRING.findall(docstring),
                }
            )

    return pruebas, errores_sintaxis


# ---------------------------------------------------------------------------
# Emparejamiento y reporte
# ---------------------------------------------------------------------------

def emparejar(escenarios: list[dict], pruebas: list[dict]):
    """Calcula cobertura directa y por requisito, y las referencias inválidas."""
    por_titulo: dict[str, list[dict]] = defaultdict(list)
    for escenario in escenarios:
        por_titulo[normalizar(escenario["titulo"])].append(escenario)

    referencias_invalidas: list[dict] = []
    for prueba in pruebas:
        for referencia in prueba["escenarios"]:
            candidatos = por_titulo.get(normalizar(referencia), [])
            if not candidatos:
                referencias_invalidas.append(
                    {
                        "prueba": prueba["id"],
                        "escenario": referencia,
                        "motivo": "no existe un escenario con ese título",
                    }
                )
            elif len(candidatos) > 1:
                referencias_invalidas.append(
                    {
                        "prueba": prueba["id"],
                        "escenario": referencia,
                        "motivo": "el título de escenario está duplicado",
                    }
                )
            elif not set(prueba["requisitos"]) & set(candidatos[0]["requisitos"]):
                referencias_invalidas.append(
                    {
                        "prueba": prueba["id"],
                        "escenario": referencia,
                        "motivo": "el escenario no pertenece al requisito declarado",
                    }
                )

    for escenario in escenarios:
        requisitos = set(escenario["requisitos"])
        titulo = normalizar(escenario["titulo"])
        directas = [
            prueba
            for prueba in pruebas
            if requisitos & set(prueba["requisitos"])
            and titulo in {normalizar(r) for r in prueba["escenarios"]}
        ]
        heredadas = [
            prueba
            for prueba in pruebas
            if requisitos & set(prueba["requisitos"]) and prueba not in directas
        ]
        escenario["pruebas_directas"] = [p["id"] for p in directas]
        escenario["pruebas_heredadas"] = [p["id"] for p in heredadas]
        if directas:
            escenario["cobertura"] = "directa"
        elif heredadas:
            escenario["cobertura"] = "por requisito"
        else:
            escenario["cobertura"] = "sin prueba"

    return referencias_invalidas


def construir_reporte(
    root: Path,
    escenarios: list[dict],
    pruebas: list[dict],
    requisitos: dict[str, dict],
    referencias_invalidas: list[dict],
    errores_sintaxis: list[dict],
    ids_seg: set[str] | None = None,
) -> dict:
    ids_validos = set(requisitos) | set(ids_seg or set())

    trazadas = [p for p in pruebas if ids_validos & set(p["requisitos"])]
    huerfanas = []
    for prueba in pruebas:
        if ids_validos & set(prueba["requisitos"]):
            continue
        if not prueba["requisitos"]:
            motivo = "sin marcador de requisito"
        else:
            motivo = "requisito inexistente: " + ", ".join(
                r for r in prueba["requisitos"] if r not in ids_validos
            )
        huerfanas.append({"prueba": prueba["id"], "motivo": motivo})

    requisitos_con_escenarios = []
    for escenario in escenarios:
        for requisito in escenario["requisitos"]:
            if requisito not in requisitos_con_escenarios:
                requisitos_con_escenarios.append(requisito)

    requisitos_sin_prueba = [
        requisito
        for requisito in requisitos_con_escenarios
        if not any(requisito in p["requisitos"] for p in pruebas)
    ]

    must = [e for e in escenarios if e["prioridad"] == "Must"]
    must_cubiertos = [e for e in must if e["cobertura"] == "directa"]
    must_sin_prueba = [e for e in must if e["cobertura"] != "directa"]

    estadisticas = {
        "escenarios": len(escenarios),
        "escenarios_must": len(must),
        "escenarios_must_con_prueba_directa": len(must_cubiertos),
        "cobertura_must": (
            len(must_cubiertos) / len(must) if must else 1.0
        ),
        "escenarios_con_prueba_directa": sum(
            1 for e in escenarios if e["cobertura"] == "directa"
        ),
        "escenarios_solo_por_requisito": sum(
            1 for e in escenarios if e["cobertura"] == "por requisito"
        ),
        "escenarios_sin_prueba": sum(
            1 for e in escenarios if e["cobertura"] == "sin prueba"
        ),
        "pruebas": len(pruebas),
        "pruebas_trazadas": len(trazadas),
        "pruebas_huerfanas": len(huerfanas),
        "requisitos_con_escenarios": len(requisitos_con_escenarios),
        "requisitos_sin_prueba": len(requisitos_sin_prueba),
        "referencias_invalidas": len(referencias_invalidas),
        "errores_sintaxis": len(errores_sintaxis),
    }

    return {
        "raiz": str(root),
        "estadisticas": estadisticas,
        "escenarios": escenarios,
        "escenarios_must_sin_prueba": [
            {
                "id": e["id"],
                "requisito": ", ".join(e["requisitos"]),
                "titulo": e["titulo"],
                "cobertura": e["cobertura"],
            }
            for e in must_sin_prueba
        ],
        "pruebas_huerfanas": huerfanas,
        "requisitos_sin_prueba": requisitos_sin_prueba,
        "referencias_invalidas": referencias_invalidas,
        "errores_sintaxis": errores_sintaxis,
    }


# ---------------------------------------------------------------------------
# Evidencia Markdown
# ---------------------------------------------------------------------------

def _celda_pruebas(escenario: dict) -> str:
    pruebas = [f"`{p}`" for p in escenario["pruebas_directas"]]
    if not pruebas:
        pruebas = [f"`{p}` (req)" for p in escenario["pruebas_heredadas"]]
    return "<br>".join(pruebas) if pruebas else "—"


def markdown(reporte: dict, requisitos: dict[str, dict]) -> str:
    stats = reporte["estadisticas"]
    lineas = [
        "# Cobertura BDD → pytest — FinancIA",
        "",
        f"> Generado por `skills/bdd-pytest-sync` el {date.today().isoformat()}.",
        "> Comando: `.venv/Scripts/python.exe "
        "skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --write`.",
        "> **No editar a mano**: se regenera desde los `.feature` y `tests/`.",
        "",
        "## Regla de emparejamiento",
        "",
        "Una prueba declara su requisito con `@pytest.mark.rf(\"RF-xx\")`, "
        "`@pytest.mark.nfr(\"NFR-xx\")` (decorador o docstring) o, para las "
        "pruebas de seguridad de `tests/security/`, "
        "`@pytest.mark.seg(\"SEG-xx\")` con el id declarado en "
        "`specs/009-seguridad-codigo-ia/spec.md`. Para acreditar "
        "un escenario concreto, el docstring de la prueba incluye "
        "`Escenario: <título exacto del .feature>`. Una prueba sin esa línea "
        "solo cuenta como cobertura *por requisito*, no como prueba directa "
        "del escenario.",
        "",
        "## Totales",
        "",
        "| Métrica | Valor |",
        "| :--- | :--- |",
        f"| Escenarios | {stats['escenarios']} |",
        f"| Escenarios Must | {stats['escenarios_must']} |",
        "| Escenarios Must con prueba directa | "
        f"{stats['escenarios_must_con_prueba_directa']} "
        f"({stats['cobertura_must']:.0%}) |",
        f"| Escenarios con prueba directa | "
        f"{stats['escenarios_con_prueba_directa']} |",
        f"| Escenarios solo con cobertura por requisito | "
        f"{stats['escenarios_solo_por_requisito']} |",
        f"| Escenarios sin ninguna prueba | {stats['escenarios_sin_prueba']} |",
        f"| Pruebas | {stats['pruebas']} |",
        f"| Pruebas trazadas | {stats['pruebas_trazadas']} |",
        f"| Pruebas huérfanas | {stats['pruebas_huerfanas']} |",
        f"| Requisitos con escenarios | {stats['requisitos_con_escenarios']} |",
        f"| Requisitos con escenarios y sin prueba | "
        f"{stats['requisitos_sin_prueba']} |",
        "",
        "## Matriz escenario → prueba",
        "",
        "| Requisito | Prioridad | Escenario | Archivo:línea | Prueba(s) | Cobertura |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    orden = {rid: indice for indice, rid in enumerate(requisitos)}
    for escenario in sorted(
        reporte["escenarios"],
        key=lambda e: (orden.get(e["requisitos"][0] if e["requisitos"] else "", 999),
                       e["archivo"], e["linea"]),
    ):
        lineas.append(
            f"| {', '.join(escenario['requisitos']) or '—'} "
            f"| {escenario['prioridad']} "
            f"| {_md(escenario['titulo'])} "
            f"| {escenario['archivo']}:{escenario['linea']} "
            f"| {_celda_pruebas(escenario)} "
            f"| {escenario['cobertura']} |"
        )

    lineas += ["", "## Escenarios Must sin prueba directa", ""]
    if reporte["escenarios_must_sin_prueba"]:
        lineas += [
            "| Escenario | Requisito | Cobertura actual |",
            "| :--- | :--- | :--- |",
        ]
        for escenario in reporte["escenarios_must_sin_prueba"]:
            lineas.append(
                f"| {_md(escenario['titulo'])} | {escenario['requisito']} "
                f"| {escenario['cobertura']} |"
            )
    else:
        lineas.append("Ninguno.")

    lineas += ["", "## Pruebas huérfanas (sin requisito válido)", ""]
    if reporte["pruebas_huerfanas"]:
        lineas += ["| Prueba | Motivo |", "| :--- | :--- |"]
        for prueba in reporte["pruebas_huerfanas"]:
            lineas.append(f"| `{prueba['prueba']}` | {prueba['motivo']} |")
    else:
        lineas.append("Ninguna.")

    lineas += ["", "## Requisitos con escenarios pero sin prueba", ""]
    if reporte["requisitos_sin_prueba"]:
        for requisito in reporte["requisitos_sin_prueba"]:
            lineas.append(f"- {requisito}")
    else:
        lineas.append("Ninguno.")

    lineas += ["", "## Referencias de escenario inválidas", ""]
    if reporte["referencias_invalidas"]:
        lineas += ["| Prueba | Escenario | Motivo |", "| :--- | :--- | :--- |"]
        for referencia in reporte["referencias_invalidas"]:
            lineas.append(
                f"| `{referencia['prueba']}` | {_md(referencia['escenario'])} "
                f"| {referencia['motivo']} |"
            )
    else:
        lineas.append("Ninguna.")

    lineas.append("")
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def cargar_ids_seguridad(root: Path) -> set[str]:
    """Ids SEG-xx válidos declarados en specs/009-seguridad-codigo-ia/spec.md.

    Una prueba ``seg("SEG-xx")`` solo es trazabilidad válida si el id existe
    en el spec de seguridad (SEG-05); si el spec no existe, el conjunto es
    vacío y toda referencia SEG queda huérfana (fail-safe).
    """

    spec_seguridad = root / "specs" / "009-seguridad-codigo-ia" / "spec.md"
    if not spec_seguridad.exists():
        return set()
    return set(SEG_EN_SPEC.findall(spec_seguridad.read_text(encoding="utf-8")))


def ejecutar(root: Path) -> tuple[dict, dict[str, dict]]:
    specs = root / "docs" / "specs"
    features_dir = specs / "features"
    requirements_path = specs / "sdd" / "requirements.yaml"
    tests_dir = root / "tests"

    faltantes = [
        str(ruta)
        for ruta in (features_dir, requirements_path, tests_dir)
        if not ruta.exists()
    ]
    if faltantes:
        raise FileNotFoundError(
            "faltan rutas requeridas: " + ", ".join(faltantes)
        )

    documento = yaml.safe_load(requirements_path.read_text(encoding="utf-8"))
    rf = {r["id"]: r for r in documento["requisitos_funcionales"]}
    nfr = {r["id"]: r for r in documento["requisitos_no_funcionales"]}
    requisitos = {**rf, **nfr}
    prioridades = {
        rid: req.get("prioridad", "—") for rid, req in rf.items()
    }
    prioridades.update({rid: "—" for rid in nfr})

    escenarios = cargar_escenarios(features_dir, prioridades)
    pruebas, errores_sintaxis = cargar_pruebas(tests_dir, root)
    referencias_invalidas = emparejar(escenarios, pruebas)
    reporte = construir_reporte(
        root,
        escenarios,
        pruebas,
        requisitos,
        referencias_invalidas,
        errores_sintaxis,
        ids_seg=cargar_ids_seguridad(root),
    )
    return reporte, requisitos


def describir(reporte: dict) -> str:
    stats = reporte["estadisticas"]
    salida = [
        f"bdd-pytest-sync — {reporte['raiz']}",
        "",
        f"Escenarios: {stats['escenarios']} "
        f"(Must {stats['escenarios_must']}, "
        f"con prueba directa {stats['escenarios_must_con_prueba_directa']}) "
        f"| Pruebas: {stats['pruebas']} "
        f"(trazadas {stats['pruebas_trazadas']}, "
        f"huérfanas {stats['pruebas_huerfanas']})",
        "",
        "[E1] Escenarios Must sin prueba directa: "
        f"{len(reporte['escenarios_must_sin_prueba'])}",
    ]
    for escenario in reporte["escenarios_must_sin_prueba"]:
        salida.append(
            f"  - {escenario['id']} [{escenario['requisito']}] "
            f"{escenario['titulo']} ({escenario['cobertura']})"
        )

    salida.append(
        "[E2] Pruebas huérfanas sin requisito: "
        f"{stats['pruebas_huerfanas']}"
    )
    for prueba in reporte["pruebas_huerfanas"]:
        salida.append(f"  - {prueba['prueba']} ({prueba['motivo']})")

    salida.append(
        "[E3] Requisitos con escenarios pero sin prueba: "
        f"{stats['requisitos_sin_prueba']}"
    )
    for requisito in reporte["requisitos_sin_prueba"]:
        salida.append(f"  - {requisito}")

    if reporte["referencias_invalidas"]:
        salida.append(
            "[E4] Referencias de escenario inválidas: "
            f"{len(reporte['referencias_invalidas'])}"
        )
        for referencia in reporte["referencias_invalidas"]:
            salida.append(
                f"  - {referencia['prueba']}: {referencia['escenario']} "
                f"({referencia['motivo']})"
            )

    if reporte["errores_sintaxis"]:
        salida.append(f"[E5] Archivos de prueba ilegibles: "
                      f"{len(reporte['errores_sintaxis'])}")
        for error in reporte["errores_sintaxis"]:
            salida.append(
                f"  - {error['archivo']}:{error['linea']} {error['detalle']}"
            )

    salida += [
        "",
        f"Cobertura Must: {stats['escenarios_must_con_prueba_directa']}/"
        f"{stats['escenarios_must']} ({stats['cobertura_must']:.0%})",
    ]
    return "\n".join(salida)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cobertura de escenarios Gherkin con pruebas pytest"
    )
    parser.add_argument("--root", default=".", help="raíz del repositorio")
    parser.add_argument(
        "--write",
        action="store_true",
        help="regenerar evidence/e2/cobertura-bdd.md",
    )
    parser.add_argument("--json", action="store_true", help="salida JSON")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 si un escenario Must no tiene prueba directa",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    try:
        reporte, requisitos = ejecutar(root)
    except (FileNotFoundError, KeyError, yaml.YAMLError) as exc:
        print(f"bdd-pytest-sync: no se pudo leer la especificación: {exc}",
              file=sys.stderr)
        sys.exit(2)

    if args.write:
        destino = root / "evidence" / "e2" / "cobertura-bdd.md"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(markdown(reporte, requisitos), encoding="utf-8")

    if args.json:
        print(json.dumps(reporte, ensure_ascii=False, indent=2))
    else:
        print(describir(reporte))
        if args.write:
            print("\nMatriz escrita en evidence/e2/cobertura-bdd.md")

    if args.strict and reporte["escenarios_must_sin_prueba"]:
        print(
            "\nFALLO: hay escenarios Must sin prueba directa.",
            file=sys.stderr,
        )
        sys.exit(1)

    if reporte["errores_sintaxis"]:
        sys.exit(2)

    if args.strict:
        print(
            "\nOK: todos los escenarios Must tienen prueba directa."
        )


if __name__ == "__main__":
    main()
