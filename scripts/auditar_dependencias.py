"""Auditoría reproducible de dependencias (SEG-10).

Verifica dos cosas sobre las dependencias declaradas:

1. **Anti-alucinación**: cada requirement de ``requirements.txt`` y
   ``requirements-dev.txt`` resuelve a una distribución instalada y su versión
   satisface el rango declarado.
2. **CVEs conocidos**: ejecuta ``pip-audit`` si hay red; si no, contrasta las
   versiones instaladas contra ``evals/seguridad/snapshot-dependencias.json``
   (con ``fecha_corte``). Sin ninguna vía se declara «no medido» (nunca Pass
   por omisión).

Uso::

    .venv/bin/python scripts/auditar_dependencias.py
    .venv/bin/python scripts/auditar_dependencias.py --json
    .venv/bin/python scripts/auditar_dependencias.py --offline

Exit codes: 0 sin hallazgos; 1 con hallazgos o «no medido»; 2 si no puede
leer los requirements.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from importlib import metadata
from pathlib import Path
from typing import Any

from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import InvalidVersion, Version

RAIZ = Path(__file__).resolve().parents[1]
REQUIREMENTS = (RAIZ / "requirements.txt", RAIZ / "requirements-dev.txt")
SNAPSHOT = RAIZ / "evals" / "seguridad" / "snapshot-dependencias.json"
TIMEOUT_PIP_AUDIT = 180


def _leer_requirements() -> list[Requirement]:
    """Lee y normaliza los requirements declarados (sin ``-r`` ni comentarios)."""

    declarados: list[Requirement] = []
    for ruta in REQUIREMENTS:
        try:
            lineas = ruta.read_text(encoding="utf-8").splitlines()
        except OSError as exc:
            raise SystemExit(f"ERROR: no se pudo leer {ruta}: {exc}") from exc
        for linea in lineas:
            texto = linea.split("#", 1)[0].strip()
            if not texto or texto.startswith("-"):
                continue
            try:
                declarados.append(Requirement(texto))
            except InvalidRequirement as exc:
                raise SystemExit(
                    f"ERROR: requirement inválido en {ruta.name}: {texto}"
                ) from exc
    return declarados


def _verificar_instalacion(
    declarados: list[Requirement],
) -> tuple[list[dict[str, str]], int]:
    """Cada requirement debe existir y cumplir su rango (anti-alucinación)."""

    hallazgos: list[dict[str, str]] = []
    verificados = 0
    for requisito in declarados:
        try:
            version = metadata.version(requisito.name)
        except metadata.PackageNotFoundError:
            hallazgos.append(
                {
                    "tipo": "paquete_no_instalado",
                    "paquete": requisito.name,
                    "detalle": (
                        "el requirement no resuelve a una distribución "
                        "instalada (posible paquete alucinado)"
                    ),
                }
            )
            continue
        verificados += 1
        especificador = requisito.specifier
        if not especificador:
            continue
        try:
            cumple = especificador.contains(
                Version(version), prereleases=True
            )
        except (InvalidSpecifier, InvalidVersion):
            continue
        if not cumple:
            hallazgos.append(
                {
                    "tipo": "version_fuera_de_rango",
                    "paquete": requisito.name,
                    "detalle": (
                        f"instalada {version}; declarado {especificador}"
                    ),
                }
            )
    return hallazgos, verificados


def _pip_audit() -> tuple[list[dict[str, Any]] | None, str]:
    """Ejecuta pip-audit; devuelve (hallazgos, motivo si no se pudo)."""

    comando = [
        sys.executable,
        "-m",
        "pip_audit",
        "-r",
        str(REQUIREMENTS[0]),
        "-r",
        str(REQUIREMENTS[1]),
        "--format",
        "json",
    ]
    try:
        corrida = subprocess.run(  # noqa: S603
            comando,
            capture_output=True,
            text=True,
            cwd=RAIZ,
            timeout=TIMEOUT_PIP_AUDIT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, f"pip-audit no ejecutó ({type(exc).__name__})"
    if not corrida.stdout.strip():
        return None, "pip-audit no devolvió JSON (sin red o error)"
    try:
        reporte = json.loads(corrida.stdout)
    except json.JSONDecodeError:
        return None, "pip-audit devolvió una salida no JSON"
    hallazgos: list[dict[str, Any]] = []
    for dependencia in reporte.get("dependencies", []):
        for vulnerabilidad in dependencia.get("vulns", []):
            hallazgos.append(
                {
                    "tipo": "cve",
                    "paquete": dependencia.get("name"),
                    "version": dependencia.get("version"),
                    "identificador": vulnerabilidad.get("id"),
                    "correccion": ", ".join(
                        vulnerabilidad.get("fix_versions", [])
                    ),
                }
            )
    return hallazgos, ""


def _verificar_snapshot() -> tuple[list[dict[str, Any]], str, str]:
    """Contrasta las versiones instaladas contra el snapshot versionado."""

    if not SNAPSHOT.is_file():
        return [], "", "no existe el snapshot de dependencias"
    try:
        documento = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [], "", f"snapshot ilegible ({type(exc).__name__})"
    fecha_corte = str(documento.get("fecha_corte", "sin fecha"))
    hallazgos: list[dict[str, Any]] = []
    for entrada in documento.get("vulnerabilidades", []):
        paquete = str(entrada.get("paquete", ""))
        rango = str(entrada.get("version") or entrada.get("version_afectada"))
        try:
            instalada = metadata.version(paquete)
        except metadata.PackageNotFoundError:
            continue
        try:
            afectada = SpecifierSet(rango).contains(
                Version(instalada), prereleases=True
            )
        except (InvalidSpecifier, InvalidVersion):
            afectada = True
        if afectada:
            hallazgos.append(
                {
                    "tipo": "cve_snapshot",
                    "paquete": paquete,
                    "version": instalada,
                    "identificador": entrada.get("cve")
                    or entrada.get("identificadores"),
                    "correccion": entrada.get("fix"),
                }
            )
    return hallazgos, fecha_corte, ""


def auditar(*, offline: bool) -> dict[str, Any]:
    """Ejecuta la auditoría y devuelve el informe estructurado."""

    declarados = _leer_requirements()
    hallazgos, verificados = _verificar_instalacion(declarados)

    modo = "pip-audit"
    fecha_corte = ""
    motivo = ""
    if offline:
        modo = "snapshot"
    else:
        cves, motivo = _pip_audit()
        if cves is not None:
            hallazgos.extend(cves)
        else:
            modo = "snapshot"

    if modo == "snapshot":
        cves, fecha_corte, motivo_snapshot = _verificar_snapshot()
        hallazgos.extend(cves)
        if motivo_snapshot and not fecha_corte:
            motivo = motivo_snapshot

    no_medido = modo == "snapshot" and not fecha_corte
    return {
        "fecha": date.today().isoformat(),
        "modo": modo,
        "fecha_corte": fecha_corte or None,
        "paquetes_verificados": verificados,
        "hallazgos": hallazgos,
        "no_medido": no_medido,
        "motivo": motivo or None,
    }


def _resumen(informe: dict[str, Any]) -> str:
    lineas = [
        f"Auditoría de dependencias ({informe['modo']})",
        f"  fecha de corte: {informe['fecha_corte'] or 'no aplica'}",
        f"  paquetes verificados: {informe['paquetes_verificados']}",
    ]
    if informe["no_medido"]:
        lineas.append(f"  NO MEDIDO: {informe['motivo']}")
    elif informe["hallazgos"]:
        lineas.append(f"  hallazgos: {len(informe['hallazgos'])}")
        for hallazgo in informe["hallazgos"]:
            lineas.append(
                "  - {tipo}: {paquete} {identificador}".format(
                    tipo=hallazgo.get("tipo"),
                    paquete=hallazgo.get("paquete"),
                    identificador=hallazgo.get("identificador")
                    or hallazgo.get("detalle")
                    or "",
                )
            )
    else:
        lineas.append("  sin hallazgos")
    return "\n".join(lineas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="no invoca pip-audit; usa solo el snapshot versionado",
    )
    args = parser.parse_args()

    informe = auditar(offline=args.offline)
    if args.json:
        print(json.dumps(informe, ensure_ascii=False, indent=2))
    else:
        print(_resumen(informe))
    if informe["no_medido"] or informe["hallazgos"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
