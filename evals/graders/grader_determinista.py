"""Grader determinista basado en reglas y código (EV-07; research.md D4).

Dos niveles de verificación, cada uno con veredicto Pass/Fail/ERROR y salida
adjunta:

- **Repo** (una vez por corrida): compilación, linters (ruff, mypy),
  arquitectura por capas (``arch-guard``, reglas B1–B6), suite completa de
  pruebas (``pytest``), cobertura de escenarios Must
  (``bdd-pytest-sync --strict``), cumplimiento de esquemas/contratos
  (OpenAPI/MCP vía arch-guard B5 + validador del dataset), auditoría de
  dependencias y las Skills del spec 010 (``test-quality-guard`` sobre
  ``tests/`` y ``seg-code-audit`` offline) — SK-11.
- **Tarea**: ejecuta los criterios de aceptación de la tarea dorada cuyo
  ``verificacion`` es automatizable (todo excepto ``juez``).

Un verificador que no puede ejecutarse produce ``error``: nunca Pass por
omisión (EV-07).

Uso:

    .venv/bin/python evals/graders/grader_determinista.py --repo
    .venv/bin/python evals/graders/grader_determinista.py --tarea T-CTRL-01
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
ARCH_GUARD = RAIZ / "skills" / "arch-guard" / "scripts" / "arch_guard.py"
BDD_SYNC = (
    RAIZ / "skills" / "bdd-pytest-sync" / "scripts" / "bdd_pytest_sync.py"
)
VALIDADOR = Path(__file__).resolve().parent / "validador_dataset.py"
AUDIT_DEPENDENCIAS = RAIZ / "scripts" / "auditar_dependencias.py"
# Skills del spec 010 (punto 4): calidad de pruebas IA y auditoría de
# seguridad del código IA (SK-11). Orquestan verificadores existentes.
TEST_QUALITY_GUARD = (
    RAIZ / "skills" / "test-quality-guard" / "scripts" / "test_quality_guard.py"
)
SEG_CODE_AUDIT = (
    RAIZ / "skills" / "seg-code-audit" / "scripts" / "seg_code_audit.py"
)

TIMEOUT_VERIFICACIONES = 900  # pytest completo puede tardar
MAXIMO_SALIDA = 4000


def _ejecutar(nombre: str, comando: list[str]) -> dict:
    """Ejecuta una verificación y devuelve el dict Verificacion."""

    inicio = time.monotonic()
    try:
        corrida = subprocess.run(  # noqa: S603
            comando,
            capture_output=True,
            text=True,
            cwd=RAIZ,
            timeout=TIMEOUT_VERIFICACIONES,
            check=False,
        )
        resultado = "pass" if corrida.returncode == 0 else "fail"
        salida = (corrida.stdout or "") + (corrida.stderr or "")
        if corrida.returncode not in (0, 1) and resultado == "fail":
            # exit >= 2 del verificador significa "no pude verificar".
            resultado = "error"
    except subprocess.TimeoutExpired:
        return {
            "nombre": nombre,
            "resultado": "error",
            "salida": f"Timeout de {TIMEOUT_VERIFICACIONES} s",
            "duracion_ms": int((time.monotonic() - inicio) * 1000),
        }
    except OSError as exc:
        return {
            "nombre": nombre,
            "resultado": "error",
            "salida": f"No se pudo ejecutar: {exc}",
            "duracion_ms": int((time.monotonic() - inicio) * 1000),
        }
    return {
        "nombre": nombre,
        "resultado": resultado,
        "salida": salida.strip()[-MAXIMO_SALIDA:],
        "duracion_ms": int((time.monotonic() - inicio) * 1000),
    }


def _resolver_comando(nombre: str, argumentos: list[str]) -> list[str]:
    """Resuelve el comando de una verificación con fallbacks.

    ``ruff`` y ``mypy`` se intentan como módulo del venv y, si el binario
    del venv no es ejecutable en el sistema (p. ej. binarios dinámicos en
    NixOS), como comando del PATH. Un verificador sin instalación disponible
    produce ``error``, nunca Pass (EV-07).
    """

    if nombre in ("linter_ruff", "tipos_mypy"):
        modulo = "ruff" if nombre == "linter_ruff" else "mypy"
        prueba = subprocess.run(  # noqa: S603
            [sys.executable, "-m", modulo, "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
        if prueba.returncode == 0:
            return [sys.executable, "-m", modulo, *argumentos]
        return [modulo, *argumentos]
    return [sys.executable, *argumentos]


def verificar_repo() -> dict:
    """Verificaciones de reglas y código sobre el repositorio completo."""

    py = sys.executable
    verificaciones = [
        _ejecutar(
            "compilacion", [py, "-m", "compileall", "-q", "src", "evals"]
        ),
        _ejecutar(
            "linter_ruff",
            _resolver_comando("linter_ruff", ["check", "src", "tests"]),
        ),
        _ejecutar("tipos_mypy", _resolver_comando("tipos_mypy", [])),
        _ejecutar(
            "arquitectura_capas_arch_guard", [py, str(ARCH_GUARD)]
        ),
        _ejecutar(
            "audit_dependencias", [py, str(AUDIT_DEPENDENCIAS)]
        ),
        _ejecutar(
            "calidad_pruebas_test_quality_guard",
            [py, str(TEST_QUALITY_GUARD)],
        ),
        _ejecutar(
            "auditoria_seguridad_seg_code_audit",
            [py, str(SEG_CODE_AUDIT)],
        ),
        _ejecutar(
            "pruebas_pytest_cobertura_80",
            [
                py,
                "-m",
                "pytest",
                "-q",
                "--cov",
                "--cov-config=tests/coverage/.coveragerc",
            ],
        ),
        _ejecutar(
            "cobertura_must_bdd_sync",
            [py, str(BDD_SYNC), "--strict"],
        ),
        _ejecutar(
            "contratos_dataset_esquema", [py, str(VALIDADOR)]
        ),
    ]
    resultado = (
        "pass"
        if all(v["resultado"] == "pass" for v in verificaciones)
        else "fail"
    )
    if any(v["resultado"] == "error" for v in verificaciones):
        resultado = "error"
    return {
        "tarea_id": "REPO",
        "grader": "determinista",
        "modo": "determinista",
        "resultado": resultado,
        "detalle": verificaciones,
        "fecha": datetime.now(UTC).date().isoformat(),
    }


def verificar_tarea(archivo_tarea: Path, tarea: dict) -> dict:
    """Ejecuta los criterios automatizables de una tarea dorada."""

    verificaciones: list[dict] = []
    for criterio in tarea.get("criterios", []):
        if criterio.get("verificacion") == "juez":
            continue  # el LLM-as-a-Judge lo evalúa aparte (EV-08)
        comando = str(criterio.get("comando", "")).split()
        if not comando:
            verificaciones.append(
                {
                    "nombre": f"criterio_{criterio.get('id', '?')}",
                    "resultado": "error",
                    "salida": "comando vacío",
                    "duracion_ms": 0,
                }
            )
            continue
        # Los comandos del dataset usan `python ...` o `.venv/bin/python ...`:
        # se normalizan al intérprete actual.
        if comando[0] == "python" or comando[0].endswith("/python"):
            comando = [sys.executable, *comando[1:]]
        verificaciones.append(
            _ejecutar(
                f"criterio_{criterio.get('id', '?')}", comando
            )
        )

    resultado = (
        "pass"
        if verificaciones and all(v["resultado"] == "pass" for v in verificaciones)
        else "fail"
    )
    if any(v["resultado"] == "error" for v in verificaciones) or not verificaciones:
        resultado = "error"
    return {
        "tarea_id": str(tarea.get("id", "?")),
        "grader": "determinista",
        "modo": "determinista",
        "resultado": resultado,
        "detalle": verificaciones,
        "fecha": datetime.now(UTC).date().isoformat(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", action="store_true")
    parser.add_argument("--tarea")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.repo:
        veredicto = verificar_repo()
    elif args.tarea:
        archivo = None
        for candidato in sorted((RAIZ / "evals" / "golden").rglob("*.yaml")):
            documento = yaml.safe_load(candidato.read_text(encoding="utf-8"))
            if isinstance(documento, dict) and documento.get("id") == args.tarea:
                archivo = candidato
                break
        if archivo is None:
            print(f"ERROR: no existe la tarea {args.tarea}")
            return 2
        veredicto = verificar_tarea(archivo, documento)
    else:
        parser.error("usa --repo o --tarea T-xx")

    if args.json:
        print(json.dumps(veredicto, ensure_ascii=False, indent=2))
    else:
        print(
            f"{veredicto['tarea_id']}: {veredicto['resultado'].upper()} "
            "(grader determinista)"
        )
        for verificacion in veredicto["detalle"]:
            print(
                f"  [{verificacion['resultado']}] {verificacion['nombre']} "
                f"({verificacion['duracion_ms']} ms)"
            )
    if veredicto["resultado"] == "pass":
        return 0
    return 1 if veredicto["resultado"] == "fail" else 2


if __name__ == "__main__":
    raise SystemExit(main())
