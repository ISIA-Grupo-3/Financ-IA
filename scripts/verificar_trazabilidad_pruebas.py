"""Verificador de trazabilidad de pruebas (EV-02, regla E2-04).

Delegado determinista: reutiliza ``skills/bdd-pytest-sync`` (el emparejador
escenario↔prueba auditado del Entregable 2) y traduce su resultado a la
política del Entregable 3:

- falla si una prueba no declara ``rf()/nfr()`` (huérfana) o declara un id
  que no existe en ``docs/specs/sdd/requirements.yaml`` (referencia inválida);
- falla si un escenario Gherkin de requisito ``Must`` queda sin prueba directa;
- exit 0 solo con trazabilidad completa.

Uso:

    .venv/bin/python scripts/verificar_trazabilidad_pruebas.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BDD_SYNC = RAIZ / "skills" / "bdd-pytest-sync" / "scripts" / "bdd_pytest_sync.py"


def main() -> int:
    corrida = subprocess.run(  # noqa: S603
        [sys.executable, str(BDD_SYNC), "--strict", "--json"],
        capture_output=True,
        text=True,
        cwd=RAIZ,
        check=False,
    )
    if not corrida.stdout.strip():
        print("verificar_trazabilidad_pruebas: bdd-pytest-sync no produjo salida")
        print(corrida.stderr)
        return 2

    # bdd-pytest-sync imprime el JSON y luego el resumen textual de --strict:
    # se decodifica únicamente el primer objeto JSON de la salida.
    try:
        reporte, _ = json.JSONDecoder().raw_decode(corrida.stdout)
    except json.JSONDecodeError as exc:
        print(
            "verificar_trazabilidad_pruebas: salida de bdd-pytest-sync "
            f"no es JSON válido: {exc}"
        )
        print(corrida.stderr)
        return 2
    errores: list[str] = []

    must_sin_prueba = reporte.get("escenarios_must_sin_prueba", [])
    if must_sin_prueba:
        errores.append(
            f"[E1] {len(must_sin_prueba)} escenario(s) Must sin prueba directa"
        )

    huerfanas = reporte.get("pruebas_huerfanas", [])
    if huerfanas:
        errores.append(
            f"[E2] {len(huerfanas)} prueba(s) sin rf()/nfr() declarado"
        )

    referencias_invalidas = reporte.get("referencias_invalidas", [])
    if referencias_invalidas:
        errores.append(
            f"[E2] {len(referencias_invalidas)} referencia(s) a requisitos "
            "que no existen en docs/specs/sdd/requirements.yaml"
        )

    if errores:
        for error in errores:
            print(f"ERROR: {error}")
        return 1

    estadisticas = reporte.get("estadisticas", {})
    print(
        "OK: trazabilidad completa — "
        f"escenarios: {estadisticas.get('escenarios', '?')}, "
        "Must cubiertos: "
        f"{estadisticas.get('escenarios_must_con_prueba_directa', '?')}"
        f"/{estadisticas.get('escenarios_must', '?')}, "
        f"pruebas trazadas: {estadisticas.get('pruebas_trazadas', '?')}, "
        "huérfanas: 0, referencias inválidas: 0"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
