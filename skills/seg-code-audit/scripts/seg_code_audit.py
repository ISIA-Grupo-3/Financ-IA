"""seg-code-audit — Skill de auditoría de seguridad del código IA (SK-05..SK-08).

Verificador determinista, sin IA, que audita en un solo comando la seguridad
del código generado por IA (specs/010, punto 4 del curso: "auditoría de
seguridad en código generado"). Orquesta tres verificaciones EXISTENTES y
añade el barrido de secretos:

- ``bateria_seguridad``: la batería negativa del spec 009
  (``pytest tests/security -m seg``, 20 pruebas).
- ``dependencias``: la auditoría anti-alucinación + CVEs del spec 009
  (``scripts/auditar_dependencias.py``); offline por defecto (snapshot
  versionado con fecha de corte), ``--online`` opcional (pip-audit).
- ``secretos``: barrido del árbol versionado con los mismos patrones de
  credencial que la prueba de regresión ``test_seg_v3_secretos.py``, más la
  política de ``.env``/``.env.example``.

Uso:

    .venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py
    .venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py --online
    .venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py --json

Exit codes: 0 si las tres verificaciones pasan; 1 si alguna falla (incluye
"no medido" en dependencias); 2 si no se puede ejecutar. Nunca Pass por
omisión (SK-06).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
AUDIT_DEPS = RAIZ / "scripts" / "auditar_dependencias.py"
ENV_EXAMPLE = RAIZ / ".env.example"
TIMEOUT_BATERIA = 300
TIMEOUT_DEPS = 180
MAXIMO_SALIDA = 4000

# Mismos patrones de credencial real que la prueba de regresión
# tests/security/test_seg_v3_secretos.py (SK-05; un solo dueño de las reglas:
# si cambian, cambian en ambos y la prueba de regresión lo exige).
_PATRONES: dict[str, str] = {
    "google_api_key": r"AIza[0-9A-Za-z_-]{35}",
    "aws_access_key": r"AKIA[0-9A-Z]{16}",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{36,}",
    "openai_key": r"sk-[A-Za-z0-9]{20,}",
    "private_key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "slack_token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
}
_SUFIJOS_BINARIOS = frozenset(
    {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2"}
)
_CLAVES_SENSIBLES = ("TOKEN", "KEY", "PASSWORD", "SECRET", "DATABASE_URL")


def _ejecutar(nombre: str, comando: list[str], timeout: int) -> dict:
    """Ejecuta una verificación externa y devuelve su veredicto."""

    try:
        corrida = subprocess.run(  # noqa: S603
            comando,
            capture_output=True,
            text=True,
            cwd=RAIZ,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "nombre": nombre,
            "veredicto": "error",
            "salida": f"Timeout de {timeout} s",
        }
    except OSError as exc:
        return {
            "nombre": nombre,
            "veredicto": "error",
            "salida": f"No se pudo ejecutar: {exc}",
        }
    veredicto = "pass" if corrida.returncode == 0 else "fail"
    if corrida.returncode not in (0, 1):
        veredicto = "error"
    salida = (corrida.stdout or "") + (corrida.stderr or "")
    return {
        "nombre": nombre,
        "veredicto": veredicto,
        "salida": salida.strip()[-MAXIMO_SALIDA:],
    }


def _verificacion_bateria() -> dict:
    """V-batería: la suite negativa del spec 009 debe estar en verde."""

    verificacion = _ejecutar(
        "bateria_seguridad",
        [sys.executable, "-m", "pytest", "tests/security", "-m", "seg", "-q"],
        TIMEOUT_BATERIA,
    )
    verificacion["modo"] = "pytest"
    return verificacion


def _verificacion_dependencias(online: bool) -> dict:
    """V-dependencias: anti-alucinación + CVEs (SEG-10), offline por defecto."""

    comando = [sys.executable, str(AUDIT_DEPS)]
    modo = "pip-audit"
    if not online:
        comando.append("--offline")
        modo = "snapshot"
    verificacion = _ejecutar("dependencias", comando, TIMEOUT_DEPS)
    verificacion["modo"] = modo
    # "no medido" es fail, nunca pass por omisión (SK-06, SEG-10).
    if "NO MEDIDO" in verificacion.get("salida", ""):
        verificacion["veredicto"] = "fail"
        verificacion["no_medido"] = True
    return verificacion


def _archivos_versionados() -> list[str]:
    salida = subprocess.run(  # noqa: S603
        ["git", "ls-files", "-z"],
        cwd=RAIZ,
        check=True,
        capture_output=True,
    ).stdout
    return [ruta for ruta in salida.decode().split("\0") if ruta]


def _verificacion_secretos() -> dict:
    """V-secretos: barrido del árbol versionado + política de .env*."""

    hallazgos: list[dict] = []
    try:
        rastreados = _archivos_versionados()
    except (subprocess.CalledProcessError, OSError) as exc:
        return {
            "nombre": "secretos",
            "veredicto": "error",
            "modo": "git",
            "hallazgos": [],
            "salida": f"no se pudo listar el árbol versionado: {exc}",
        }

    for relativa in rastreados:
        ruta = RAIZ / relativa
        if ruta.suffix.lower() in _SUFIJOS_BINARIOS or not ruta.is_file():
            continue
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for nombre, patron in _PATRONES.items():
            for coincidencia in _iterar_patron(patron, texto):
                hallazgos.append(
                    {
                        "archivo": relativa,
                        "linea": coincidencia,
                        "tipo": nombre,
                        "detalle": (
                            "credencial con formato real versionada "
                            f"(patrón {nombre}); fragmento recortado"
                        ),
                    }
                )

    if ".env" in set(rastreados):
        hallazgos.append(
            {
                "archivo": ".env",
                "linea": None,
                "tipo": "env_versionado",
                "detalle": ".env está versionado; debe estar solo en .gitignore",
            }
        )
    else:
        ignorado = subprocess.run(  # noqa: S603
            ["git", "check-ignore", "-q", ".env"],
            cwd=RAIZ,
            check=False,
            capture_output=True,
        )
        if ignorado.returncode != 0:
            hallazgos.append(
                {
                    "archivo": ".env",
                    "linea": None,
                    "tipo": "env_sin_gitignore",
                    "detalle": ".env no está en .gitignore",
                }
            )

    if ENV_EXAMPLE.is_file():
        for numero, linea in enumerate(
            ENV_EXAMPLE.read_text(encoding="utf-8").splitlines(), 1
        ):
            if not linea or linea.lstrip().startswith("#") or "=" not in linea:
                continue
            clave, _, valor = linea.partition("=")
            if any(marca in clave.upper() for marca in _CLAVES_SENSIBLES):
                if valor != "" and "change-me" not in valor:
                    hallazgos.append(
                        {
                            "archivo": ".env.example",
                            "linea": numero,
                            "tipo": "placeholder_invalido",
                            "detalle": (
                                f"{clave} debe ser vacío o un placeholder "
                                "change-me*"
                            ),
                        }
                    )

    return {
        "nombre": "secretos",
        "veredicto": "fail" if hallazgos else "pass",
        "modo": "git+regex",
        "hallazgos": hallazgos,
        "archivos_rastreados": len(rastreados),
    }


def _iterar_patron(patron: str, texto: str) -> list[int]:
    """Líneas donde el patrón matchea."""

    compilado = re.compile(patron)
    lineas: list[int] = []
    for numero, linea in enumerate(texto.splitlines(), 1):
        if compilado.search(linea):
            lineas.append(numero)
    return lineas


def auditar(online: bool = False) -> dict:
    """Ejecuta las tres verificaciones y devuelve el reporte."""

    verificaciones = [
        _verificacion_bateria(),
        _verificacion_dependencias(online),
        _verificacion_secretos(),
    ]
    if any(v["veredicto"] == "error" for v in verificaciones):
        resultado = "error"
    elif any(v["veredicto"] == "fail" for v in verificaciones):
        resultado = "fail"
    else:
        resultado = "pass"
    return {
        "skill": "seg-code-audit",
        "modo": "online" if online else "offline",
        "verificaciones": verificaciones,
        "resultado": resultado,
        "fecha": date.today().isoformat(),
    }


def _imprimir(reporte: dict) -> None:
    print(f"seg-code-audit — modo {reporte['modo']}")
    for verificacion in reporte["verificaciones"]:
        veredicto = verificacion["veredicto"].upper()
        modo = verificacion.get("modo", "")
        print(f"  [{veredicto}] {verificacion['nombre']} ({modo})")
        for hallazgo in verificacion.get("hallazgos", []):
            linea = hallazgo.get("linea") or "-"
            print(
                f"      {hallazgo['tipo']} {hallazgo['archivo']}:{linea} "
                f"— {hallazgo['detalle']}"
            )
        if verificacion.get("no_medido"):
            print("      NO MEDIDO: la auditoría de dependencias no pudo "
                  "verificar CVEs por ninguna vía")
        salida = verificacion.get("salida", "")
        if veredicto != "PASS" and salida:
            for linea in salida.splitlines()[-8:]:
                print(f"      | {linea}")
        if "archivos_rastreados" in verificacion:
            print(
                f"      archivos rastreados: "
                f"{verificacion['archivos_rastreados']}"
            )
    if reporte["resultado"] == "pass":
        print("OK: auditoría de seguridad del código IA en verde.")
    else:
        print(f"RESULTADO: {reporte['resultado'].upper()}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--online",
        action="store_true",
        help="usa pip-audit para CVEs (requiere red); por defecto offline",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    reporte = auditar(online=args.online)
    if args.json:
        print(json.dumps(reporte, ensure_ascii=False, indent=2))
    else:
        _imprimir(reporte)
    if reporte["resultado"] == "pass":
        return 0
    return 1 if reporte["resultado"] == "fail" else 2


if __name__ == "__main__":
    raise SystemExit(main())
