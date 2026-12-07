#!/usr/bin/env python3
"""arch-guard: auditor determinista de arquitectura de FinancIA.

Verifica las reglas B1..B6 sobre el código real, sin LLM y sin ejecutar la
aplicación. La fuente de verdad de los contratos es OpenAPI/MCP y la de las
tablas de negocio es ``specs/007-prototipo-financia/data-model.md``.

Uso:
    python skills/arch-guard/scripts/arch_guard.py
    python skills/arch-guard/scripts/arch_guard.py --json
    python skills/arch-guard/scripts/arch_guard.py --root /ruta/a/copia

Código de salida: 0 si no hay violaciones, 1 si hay al menos una, 2 si el
análisis no puede ejecutarse (por ejemplo, falta un contrato).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

try:
    import yaml
except ImportError:  # pragma: no cover - dependencia declarada en pyproject
    yaml = None  # type: ignore[assignment]


HTTP_METHODS = {
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "options",
    "head",
    "trace",
}

LLM_SDK_PREFIXES = (
    "google.genai",
    "google.generativeai",
    "openai",
    "anthropic",
    "cohere",
    "mistralai",
    "ollama",
)

# Tablas excluidas de B6 por diseño, no por conveniencia:
# - organizaciones: es la raíz del tenant, no un dato tenant.
# - documentos_fuente/fragmentos: catálogo normativo global y versionado.
# - tablas shared: infraestructura técnica transversal.
TABLAS_EXENTAS_B6 = {
    "organizaciones",
    "documentos_fuente",
    "fragmentos",
    "idempotency_keys",
    "outbox_eventos",
    "eventos_consumidos",
}

# Columnas que identifican al padre tenant de una tabla hija. Una lectura por
# estas columnas se considera acotada al tenant siempre que el padre lo esté.
FK_PADRE_TENANT = {
    "convenio_id",
    "gasto_id",
    "propuesta_id",
    "informe_id",
    "consulta_id",
}

RULES = {
    "B1": "Ningún contexto importa domain ni application de otro contexto.",
    "B2": "Ningún router de api importa infrastructure de un contexto.",
    "B3": "El SDK del LLM solo se importa en adaptadores de infrastructure.",
    "B4": "El servidor MCP no importa SQLAlchemy ni infrastructure de contextos.",
    "B5": "Endpoints OpenAPI y herramientas MCP coinciden con el código.",
    "B6": "Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran.",
}


@dataclass(frozen=True)
class Violation:
    regla: str
    archivo: str
    linea: int
    mensaje: str


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _iter_python(directory: Path) -> list[Path]:
    if not directory.exists():
        return []
    return sorted(
        path for path in directory.rglob("*.py") if "__pycache__" not in path.parts
    )


def _imported_modules(node: ast.AST) -> list[str]:
    """Devuelve los módulos completos que un nodo import/importfrom referencia."""

    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        base = "." * node.level + (node.module or "")
        if not base:
            return [alias.name for alias in node.names]
        modulos = [base]
        for alias in node.names:
            if alias.name != "*":
                modulos.append(f"{base}.{alias.name}")
        return modulos
    return []


def _texto_modulo(path: Path, root: Path) -> str:
    return _rel(path, root)


def _check_b1(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    contexts = root / "src" / "financia" / "contexts"
    patron = re.compile(
        r"^financia\.contexts\.([a-z_]+)\.(domain|application)(?:\.|$)"
    )
    for path in _iter_python(contexts):
        partes = path.relative_to(contexts).parts
        if not partes:
            continue
        contexto_actual = partes[0]
        tree = _parse(path)
        for node in ast.walk(tree):
            for modulo in _imported_modules(node):
                match = patron.match(modulo)
                if not match:
                    continue
                contexto_importado = match.group(1)
                if contexto_importado == contexto_actual:
                    continue
                violations.append(
                    Violation(
                        "B1",
                        _texto_modulo(path, root),
                        getattr(node, "lineno", 1),
                        (
                            f"{contexto_actual} importa "
                            f"{match.group(2)} de {contexto_importado}: "
                            f"{modulo}"
                        ),
                    )
                )
                break
    return violations


def _check_b2(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    routers = root / "src" / "financia" / "api" / "routers"
    patron = re.compile(r"^financia\.contexts\.([a-z_]+)\.infrastructure(?:\.|$)")
    for path in _iter_python(routers):
        tree = _parse(path)
        for node in ast.walk(tree):
            for modulo in _imported_modules(node):
                if patron.match(modulo):
                    violations.append(
                        Violation(
                            "B2",
                            _texto_modulo(path, root),
                            getattr(node, "lineno", 1),
                            (
                                "el router importa infrastructure directamente: "
                                f"{modulo}; use financia.api.composition"
                            ),
                        )
                    )
                    break
    return violations


def _contextos_con_puerto_llm(root: Path) -> set[str]:
    contextos: set[str] = set()
    contexts = root / "src" / "financia" / "contexts"
    if not contexts.exists():
        return contextos
    for contexto in sorted(path for path in contexts.iterdir() if path.is_dir()):
        application = contexto / "application"
        for path in _iter_python(application):
            if re.search(r"\bLLMProvider\b", path.read_text(encoding="utf-8")):
                contextos.add(contexto.name)
                break
    return contextos


def _es_sdk_llm(modulo: str) -> bool:
    return modulo == "google.genai" or any(
        modulo == prefijo or modulo.startswith(prefijo + ".")
        for prefijo in LLM_SDK_PREFIXES
    )


def _check_b3(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    contextos_permitidos = _contextos_con_puerto_llm(root)
    financia = root / "src" / "financia"
    patron_infra = re.compile(
        r"^contexts/([a-z_]+)/infrastructure(?:/|$)"
    )
    for path in _iter_python(financia):
        rel = _rel(path, root)
        match_infra = patron_infra.search(
            "/".join(rel.split("/")[2:]) if rel.startswith("src/financia/") else rel
        )
        contexto_infra = match_infra.group(1) if match_infra else None
        tree = _parse(path)
        for node in ast.walk(tree):
            for modulo in _imported_modules(node):
                if not _es_sdk_llm(modulo):
                    continue
                permitido = (
                    contexto_infra is not None
                    and contexto_infra in contextos_permitidos
                    and f"/contexts/{contexto_infra}/infrastructure/" in rel
                )
                if permitido:
                    continue
                violations.append(
                    Violation(
                        "B3",
                        rel,
                        getattr(node, "lineno", 1),
                        (
                            "el SDK del LLM solo puede importarse desde un "
                            f"adaptador de infrastructure con puerto LLM: {modulo}"
                        ),
                    )
                )
                break
    return violations


def _check_b4(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    mcp = root / "src" / "financia_mcp"
    patron_infra = re.compile(r"^financia\.contexts\.([a-z_]+)\.infrastructure(?:\.|$)")
    for path in _iter_python(mcp):
        tree = _parse(path)
        for node in ast.walk(tree):
            for modulo in _imported_modules(node):
                es_sqlalchemy = modulo == "sqlalchemy" or modulo.startswith(
                    "sqlalchemy."
                )
                es_driver = modulo in {"asyncpg", "psycopg", "psycopg2"}
                es_infra_contexto = bool(patron_infra.match(modulo))
                if not (es_sqlalchemy or es_driver or es_infra_contexto):
                    continue
                violations.append(
                    Violation(
                        "B4",
                        _texto_modulo(path, root),
                        getattr(node, "lineno", 1),
                        (
                            "el servidor MCP no puede acceder al negocio por "
                            f"infrastructure ni por base de datos: {modulo}"
                        ),
                    )
                )
                break
    return violations


def _join_path(*partes: str) -> str:
    segmentos: list[str] = []
    for parte in partes:
        if not parte:
            continue
        for segmento in parte.split("/"):
            if segmento:
                segmentos.append(segmento)
    return "/" + "/".join(segmentos) if segmentos else "/"


def _cargar_openapi(root: Path) -> dict:
    if yaml is None:
        raise RuntimeError(
            "Falta PyYAML. Instale las dependencias del proyecto "
            "(.venv) para auditar B5."
        )
    path = (
        root
        / "specs"
        / "007-prototipo-financia"
        / "contracts"
        / "openapi.yaml"
    )
    if not path.exists():
        raise RuntimeError(f"No existe el contrato OpenAPI: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _lineas_de_paths(texto: str) -> dict[str, int]:
    lineas: dict[str, int] = {}
    for numero, linea in enumerate(texto.splitlines(), start=1):
        match = re.match(r"^  (/[^:]+):\s*$", linea)
        if match:
            lineas[match.group(1)] = numero
    return lineas


def _endpoints_contrato(openapi: dict) -> set[tuple[str, str]]:
    endpoints: set[tuple[str, str]] = set()
    servers = openapi.get("servers") or [{"url": ""}]
    prefijo_global = urlparse(servers[0].get("url", "")).path.rstrip("/")
    for ruta, operacion in (openapi.get("paths") or {}).items():
        if not isinstance(operacion, dict):
            continue
        prefijo = prefijo_global
        servidores = operacion.get("servers")
        if servidores:
            prefijo = urlparse(servidores[0].get("url", "")).path.rstrip("/")
        completa = _join_path(prefijo, ruta)
        for metodo in operacion:
            if metodo.lower() in HTTP_METHODS:
                endpoints.add((metodo.upper(), completa))
    return endpoints


def _prefijos_router(tree: ast.Module) -> dict[str, str]:
    prefijos: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        if not isinstance(node.value, ast.Call):
            continue
        func = node.value.func
        nombre = func.id if isinstance(func, ast.Name) else None
        if nombre != "APIRouter":
            continue
        prefijo = ""
        for keyword in node.value.keywords:
            if keyword.arg == "prefix" and isinstance(keyword.value, ast.Constant):
                prefijo = str(keyword.value.value)
        prefijos[node.targets[0].id] = prefijo
    return prefijos


def _rutas_router(tree: ast.Module) -> list[tuple[str, str, str, int]]:
    rutas: list[tuple[str, str, str, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorador in node.decorator_list:
            if not isinstance(decorador, ast.Call):
                continue
            func = decorador.func
            if not isinstance(func, ast.Attribute):
                continue
            metodo = func.attr.lower()
            if metodo not in HTTP_METHODS:
                continue
            if not isinstance(func.value, ast.Name):
                continue
            if not decorador.args or not isinstance(decorador.args[0], ast.Constant):
                continue
            ruta = str(decorador.args[0].value)
            rutas.append((func.value.id, metodo.upper(), ruta, decorador.lineno))
    return rutas


def _incluir_routers(
    root: Path,
) -> list[tuple[str, str, str, int]]:
    """Devuelve (modulo, atributo_router, prefijo, linea) de app.include_router."""

    app_path = root / "src" / "financia" / "api" / "app.py"
    if not app_path.exists():
        raise RuntimeError(f"No existe la app FastAPI: {app_path}")
    tree = _parse(app_path)
    alias_modulo: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                if alias.name == "*":
                    continue
                nombre_local = alias.asname or alias.name
                alias_modulo[nombre_local] = f"{node.module}.{alias.name}"
    inclusiones: list[tuple[str, str, str, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not isinstance(func, ast.Attribute) or func.attr != "include_router":
            continue
        if not node.args or not isinstance(node.args[0], ast.Attribute):
            continue
        router = node.args[0]
        if not isinstance(router.value, ast.Name):
            continue
        alias = router.value.id
        modulo = alias_modulo.get(alias, f"financia.api.routers.{alias}")
        prefijo = ""
        for keyword in node.keywords:
            if keyword.arg == "prefix" and isinstance(keyword.value, ast.Constant):
                prefijo = str(keyword.value.value)
        inclusiones.append((modulo, router.attr, prefijo, node.lineno))
    return inclusiones


def _modulo_a_path(root: Path, modulo: str) -> Path:
    return root / "src" / (modulo.replace(".", "/") + ".py")


def _endpoints_codigo(root: Path) -> dict[tuple[str, str], tuple[str, int]]:
    endpoints: dict[tuple[str, str], tuple[str, int]] = {}
    for modulo, atributo, prefijo_include, _ in _incluir_routers(root):
        path = _modulo_a_path(root, modulo)
        if not path.exists():
            continue
        tree = _parse(path)
        prefijos = _prefijos_router(tree)
        prefijo_router = prefijos.get(atributo, "")
        for router_attr, metodo, ruta, linea in _rutas_router(tree):
            if router_attr != atributo:
                continue
            completa = _join_path(prefijo_include, prefijo_router, ruta)
            endpoints[(metodo, completa)] = (_rel(path, root), linea)
    return endpoints


def _herramientas_contrato(root: Path) -> dict[str, int]:
    path = (
        root
        / "specs"
        / "007-prototipo-financia"
        / "contracts"
        / "mcp-tools.md"
    )
    if not path.exists():
        raise RuntimeError(f"No existe el contrato MCP: {path}")
    herramientas: dict[str, int] = {}
    for numero, linea in enumerate(
        path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        match = re.match(r"^###\s+3\.\d+\s+`([a-z_]+)`\s*$", linea)
        if match:
            herramientas[match.group(1)] = numero
    return herramientas


def _herramientas_codigo(root: Path) -> dict[str, tuple[str, int]]:
    herramientas: dict[str, tuple[str, int]] = {}
    mcp = root / "src" / "financia_mcp"
    for path in _iter_python(mcp):
        tree = _parse(path)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not isinstance(func, ast.Attribute) or func.attr != "tool":
                continue
            for keyword in node.keywords:
                if keyword.arg != "name" or not isinstance(
                    keyword.value, ast.Constant
                ):
                    continue
                nombre = str(keyword.value.value)
                herramientas[nombre] = (_rel(path, root), node.lineno)
    return herramientas


def _check_b5(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    openapi = _cargar_openapi(root)
    contrato = _endpoints_contrato(openapi)
    codigo = _endpoints_codigo(root)
    openapi_path = (
        root
        / "specs"
        / "007-prototipo-financia"
        / "contracts"
        / "openapi.yaml"
    )
    texto_openapi = openapi_path.read_text(encoding="utf-8")
    lineas_openapi = _lineas_de_paths(texto_openapi)

    for metodo, ruta in sorted(contrato - set(codigo)):
        linea = lineas_openapi.get(ruta, 1)
        violations.append(
            Violation(
                "B5",
                _rel(openapi_path, root),
                linea,
                f"endpoint del contrato sin implementación: {metodo} {ruta}",
            )
        )
    for metodo, ruta in sorted(set(codigo) - contrato):
        archivo, linea = codigo[(metodo, ruta)]
        violations.append(
            Violation(
                "B5",
                archivo,
                linea,
                f"endpoint implementado sin contrato: {metodo} {ruta}",
            )
        )

    contrato_mcp = _herramientas_contrato(root)
    codigo_mcp = _herramientas_codigo(root)
    mcp_path = (
        root
        / "specs"
        / "007-prototipo-financia"
        / "contracts"
        / "mcp-tools.md"
    )
    for nombre in sorted(set(contrato_mcp) - set(codigo_mcp)):
        violations.append(
            Violation(
                "B5",
                _rel(mcp_path, root),
                contrato_mcp[nombre],
                f"herramienta MCP del contrato sin implementación: {nombre}",
            )
        )
    for nombre in sorted(set(codigo_mcp) - set(contrato_mcp)):
        archivo, linea = codigo_mcp[nombre]
        violations.append(
            Violation(
                "B5",
                archivo,
                linea,
                f"herramienta MCP implementada sin contrato: {nombre}",
            )
        )
    return violations


def _tablas_negocio(root: Path) -> set[str]:
    path = root / "specs" / "007-prototipo-financia" / "data-model.md"
    if not path.exists():
        raise RuntimeError(f"No existe el data-model: {path}")
    texto = path.read_text(encoding="utf-8")
    tablas: set[str] = set()
    en_mapa = False
    for linea in texto.splitlines():
        if linea.startswith("## 2."):
            en_mapa = True
            continue
        if en_mapa and linea.startswith("## "):
            break
        if not en_mapa or not linea.startswith("|"):
            continue
        columnas = linea.split("|")
        if len(columnas) < 4:
            continue
        tablas.update(re.findall(r"`([a-z_]+)`", columnas[3]))
    return tablas - TABLAS_EXENTAS_B6


def _modelos_orm(root: Path) -> list[tuple[str, str, int, set[str], Path]]:
    """Devuelve (tabla, clase, linea, atributos, path) de cada modelo."""

    modelos: list[tuple[str, str, int, set[str], Path]] = []
    for path in _iter_python(root / "src" / "financia"):
        if path.name != "models.py":
            continue
        tree = _parse(path)
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            tabla: str | None = None
            atributos: set[str] = set()
            for item in node.body:
                if isinstance(item, ast.Assign):
                    for target in item.targets:
                        if not isinstance(target, ast.Name):
                            continue
                        atributos.add(target.id)
                        if (
                            target.id == "__tablename__"
                            and isinstance(item.value, ast.Constant)
                        ):
                            tabla = str(item.value.value)
                elif isinstance(item, ast.AnnAssign) and isinstance(
                    item.target, ast.Name
                ):
                    atributos.add(item.target.id)
            if tabla:
                modelos.append((tabla, node.name, node.lineno, atributos, path))
    return modelos


def _tiene_organizacion(atributos: set[str]) -> bool:
    return "organizacion_id" in atributos


def _es_consulta_lectura_raiz(
    node: ast.Call, padres: dict[ast.AST, ast.AST]
) -> bool:
    actual: ast.AST = node
    padre = padres.get(actual)
    while isinstance(padre, ast.Attribute) and padre.value is actual:
        actual = padre
        padre = padres.get(actual)
    return isinstance(actual, ast.Call)


def _select_base(node: ast.Call) -> ast.Call | None:
    """Desciende por la cadena ``select(...).where(...).order_by(...)``."""

    if isinstance(node.func, ast.Name) and node.func.id == "select":
        return node
    if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Call):
        return _select_base(node.func.value)
    return None


def _nombres_seleccionados(node: ast.Call) -> list[str]:
    nombres: list[str] = []
    if not isinstance(node.func, ast.Name) or node.func.id != "select":
        return nombres
    for argumento in node.args:
        if isinstance(argumento, ast.Name):
            nombres.append(argumento.id)
        elif isinstance(argumento, ast.Attribute):
            nombres.append(argumento.attr)
    return nombres


def _padres_ast(tree: ast.Module) -> dict[ast.AST, ast.AST]:
    padres: dict[ast.AST, ast.AST] = {}
    for nodo in ast.walk(tree):
        for hijo in ast.iter_child_nodes(nodo):
            padres[hijo] = nodo
    return padres


def _check_b6(root: Path) -> list[Violation]:
    violations: list[Violation] = []
    tablas = _tablas_negocio(root)
    modelos = _modelos_orm(root)
    clase_a_tabla: dict[str, str] = {}
    for tabla, clase, linea, atributos, path in modelos:
        clase_a_tabla[clase] = tabla
        if tabla in tablas and not _tiene_organizacion(atributos):
            violations.append(
                Violation(
                    "B6",
                    _rel(path, root),
                    linea,
                    (
                        f"la tabla de negocio {tabla} no declara la columna "
                        "organizacion_id"
                    ),
                )
            )

    # Lecturas: solo la capa que consulta la base (infrastructure y
    # composición). Los serializadores reciben agregados ya filtrados.
    for path in _iter_python(root / "src" / "financia"):
        rel = _rel(path, root)
        es_infra = "/contexts/" in rel and "/infrastructure/" in rel
        es_composicion = rel.endswith("/api/composition.py")
        if not (es_infra or es_composicion):
            continue
        tree = _parse(path)
        padres = _padres_ast(tree)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            if not _es_consulta_lectura_raiz(node, padres):
                continue
            base = _select_base(node)
            if base is None:
                continue
            seleccionados = _nombres_seleccionados(base)
            negocios = [
                clase
                for clase in seleccionados
                if clase_a_tabla.get(clase) in tablas
            ]
            if not negocios:
                continue
            texto = ast.unparse(node)
            if "organizacion_id" in texto:
                continue
            if any(f".{fk}" in texto for fk in FK_PADRE_TENANT):
                continue
            tablas_afectadas = sorted(
                {clase_a_tabla[clase] for clase in negocios}
            )
            violations.append(
                Violation(
                    "B6",
                    rel,
                    node.lineno,
                    (
                        "consulta de lectura sin filtro de organización sobre "
                        f"{', '.join(tablas_afectadas)}"
                    ),
                )
            )
    return violations


def _resumen(violations: list[Violation]) -> dict[str, int]:
    return {
        regla: sum(1 for item in violations if item.regla == regla)
        for regla in sorted(RULES)
    }


def _imprimir_humano(root: Path, violations: list[Violation]) -> None:
    print(f"arch-guard — {root}")
    print("")
    resumen = _resumen(violations)
    for regla in sorted(RULES):
        print(f"[{regla}] {RULES[regla]} Violaciones: {resumen[regla]}")
    print("")
    if not violations:
        print("OK: 0 violaciones de arquitectura.")
        return
    for item in violations:
        print(f"{item.regla} {item.archivo}:{item.linea} {item.mensaje}")
    print("")
    print(f"TOTAL: {len(violations)} violaciones")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Auditor determinista de arquitectura de FinancIA (B1..B6)."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Raíz del repositorio a auditar (por defecto, la de la Skill).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emite el reporte como JSON.",
    )
    args = parser.parse_args(argv)

    root = (
        args.root.resolve()
        if args.root is not None
        else Path(__file__).resolve().parents[3]
    )
    if not (root / "src" / "financia").is_dir():
        print(
            f"No se encuentra src/financia bajo {root}; use --root.",
            file=sys.stderr,
        )
        return 2

    try:
        violations: list[Violation] = []
        violations.extend(_check_b1(root))
        violations.extend(_check_b2(root))
        violations.extend(_check_b3(root))
        violations.extend(_check_b4(root))
        violations.extend(_check_b5(root))
        violations.extend(_check_b6(root))
    except (RuntimeError, SyntaxError, OSError) as exc:
        print(f"arch-guard no pudo completar el análisis: {exc}", file=sys.stderr)
        return 2

    violations.sort(key=lambda item: (item.regla, item.archivo, item.linea))

    if args.json:
        print(
            json.dumps(
                {
                    "raiz": str(root),
                    "reglas": RULES,
                    "resumen": _resumen(violations),
                    "total": len(violations),
                    "violaciones": [asdict(item) for item in violations],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        _imprimir_humano(root, violations)
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
