"""Orquestador de mediciones NFR del Entregable 3 (EV-04, regla E2-05).

Re-ejecuta los scripts de medición versionados del Entregable 2 contra el
stack de la rama ``entregable-3`` y archiva cada salida con fecha, comando y
resultado en ``evidence/e3/``. No inventa mediciones: un NFR sin medición se
declara ``no medido`` (precedente honesto de ``evidence/e2/nfr-mediciones.md``).

Mediciones:

- **NFR-01 / NFR-04**: ``scripts/load_test.py`` (20 RPS, tasa 5xx).
- **NFR-02**: ``scripts/assistant_latency.py --mode simulado``.
- **NFR-03**: medición propia: crea Soportes por el API y mide el P95/P99 del
  endpoint de propuesta de extracción en modo simulado.
- **NFR-06**: ``scripts/resilience/nfr06_llm.py``.
- **NFR-11**: ``scripts/concurrency/nfr11_confirmaciones.py``.
- **NFR-05 / NFR-07 / NFR-08 / NFR-09 / NFR-10**: no medidos en esta corrida
  (operativos o requieren set etiquetado); se declaran explícitamente.

Uso:

    .venv/bin/python scripts/medir_nfr_e3.py [--duracion 60] [--muestras 10]
"""

from __future__ import annotations

import argparse
import asyncio
import io
import json
import math
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
EVIDENCIA = RAIZ / "evidence" / "e3"
MANIFIESTO = RAIZ / "evidence" / "e2" / "carga-seed.json"
API = "http://127.0.0.1:8000"

_UMBRAL = {
    "NFR-01": ("P95 <= 300 ms y P99 <= 800 ms", 300.0, 800.0),
    "NFR-02": ("P95 <= 6000 ms y P99 <= 10000 ms", 6000.0, 10000.0),
    "NFR-03": ("P95 <= 12000 ms y P99 <= 20000 ms", 12000.0, 20000.0),
}


def _percentil(valores: list[float], q: float) -> float:
    ordenados = sorted(valores)
    indice = max(0, math.ceil(q * len(ordenados)) - 1)
    return round(ordenados[min(indice, len(ordenados) - 1)], 2)


def _ejecutar(comando: list[str], salida: Path) -> dict:
    """Ejecuta un script versionado y archiva comando + salida."""

    inicio = time.monotonic()
    corrida = subprocess.run(  # noqa: S603
        comando,
        capture_output=True,
        text=True,
        cwd=RAIZ,
        check=False,
    )
    duracion = round(time.monotonic() - inicio, 2)
    texto = (
        f"# Comando\n\n```bash\n{' '.join(comando)}\n```\n\n"
        f"# Salida (exit {corrida.returncode}, {duracion} s)\n\n"
        f"```text\n{corrida.stdout[-8000:]}\n```\n"
    )
    if corrida.stderr.strip():
        texto += f"\n# stderr\n\n```text\n{corrida.stderr[-2000:]}\n```\n"
    salida.write_text(texto, encoding="utf-8")
    return {
        "comando": " ".join(comando),
        "exit": corrida.returncode,
        "duracion_s": duracion,
        "stdout": corrida.stdout,
    }


def _salud_api() -> bool:
    try:
        respuesta = httpx.get(f"{API}/health", timeout=5)
        return respuesta.status_code == 200
    except httpx.HTTPError:
        return False


async def _medir_nfr03(muestras: int) -> dict:
    """Crea Soportes y mide la latencia del endpoint de propuesta."""

    manifiesto = json.loads(MANIFIESTO.read_text(encoding="utf-8"))
    organizacion = manifiesto["organizaciones"][0]
    convenio = organizacion["convenios"][0]
    rubro = convenio["rubros"][0]
    cabeceras = {
        "X-Organizacion-Id": organizacion["id"],
        "X-User-Id": organizacion["usuarioId"],
        "X-Rol": "tesorero",
    }
    pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
    latencias: list[float] = []
    async with httpx.AsyncClient(base_url=API, timeout=30) as cliente:
        for indice in range(muestras):
            creacion = await cliente.post(
                "/api/v1/gastos",
                headers=cabeceras,
                data={
                    "convenioId": convenio["id"],
                    "rubroId": rubro["id"],
                    "valor": "10000.00",
                    "fechaSoporte": "2026-06-15",
                    "proveedorNombre": f"Papeleria Medicion {indice}",
                    "proveedorNit": "900.123.456-6",
                    "esAdministrativo": "false",
                },
                files={
                    "soporte": (
                        f"medicion-{indice}.pdf",
                        io.BytesIO(pdf),
                        "application/pdf",
                    )
                },
            )
            if creacion.status_code >= 400:
                raise RuntimeError(
                    f"Creacion de gasto fallo: {creacion.status_code} "
                    f"{creacion.text[:200]}"
                )
            gasto_id = creacion.json()["id"]
            inicio = time.monotonic()
            propuesta = await cliente.post(
                f"/api/v1/gastos/{gasto_id}/propuesta",
                headers=cabeceras,
            )
            latencia = (time.monotonic() - inicio) * 1000
            if propuesta.status_code >= 400:
                raise RuntimeError(
                    f"Propuesta fallo: {propuesta.status_code} "
                    f"{propuesta.text[:200]}"
                )
            latencias.append(round(latencia, 2))
    p95 = _percentil(latencias, 0.95)
    p99 = _percentil(latencias, 0.99)
    _, umbral_p95, umbral_p99 = _UMBRAL["NFR-03"]
    return {
        "muestras": len(latencias),
        "P95_ms": p95,
        "P99_ms": p99,
        "cumple": p95 <= umbral_p95 and p99 <= umbral_p99,
        "modo": "simulado",
    }


def _primer_json(salida: str):
    """Decodifica el primer objeto o lista JSON de la salida de un script."""

    try:
        inicio = salida.index("{") if "{" in salida else salida.index("[")
    except ValueError:
        return None
    try:
        datos, _ = json.JSONDecoder().raw_decode(salida[inicio:])
        return datos
    except json.JSONDecodeError:
        return None


def _buscar(datos, *claves: str):
    """Busca claves recursivamente en el JSON de salida del script."""

    if isinstance(datos, dict):
        for clave in claves:
            if clave in datos and datos[clave] is not None:
                return datos[clave]
        for valor in datos.values():
            encontrado = _buscar(valor, *claves)
            if encontrado is not None:
                return encontrado
    elif isinstance(datos, list):
        for valor in datos:
            encontrado = _buscar(valor, *claves)
            if encontrado is not None:
                return encontrado
    return None


def _extraer_nfr01_04(salida: str) -> dict:
    """Lee el JSON de load_test (claves ``p95Ms``/``p99Ms``/``tasa5xx``)."""

    datos = _primer_json(salida)
    if datos is None:
        return {"P95_ms": None, "P99_ms": None, "tasa_5xx": None, "cumple": False}
    p95 = _buscar(datos, "p95Ms", "p95_ms", "P95_ms")
    p99 = _buscar(datos, "p99Ms", "p99_ms", "P99_ms")
    tasa_5xx = _buscar(datos, "tasa5xx", "tasa_5xx", "tasa_5xx_pct")
    _, umbral_p95, umbral_p99 = _UMBRAL["NFR-01"]
    cumple = (
        p95 is not None
        and p99 is not None
        and p95 <= umbral_p95
        and p99 <= umbral_p99
        and tasa_5xx is not None
        and float(tasa_5xx) <= 0.5
    )
    return {
        "P95_ms": p95,
        "P99_ms": p99,
        "tasa_5xx": tasa_5xx,
        "cumple": cumple,
    }


def _extraer_nfr02(salida: str) -> dict:
    """Lee el JSON de assistant_latency (``p95TotalMs``/``p99TotalMs``)."""

    datos = _primer_json(salida)
    if datos is None:
        return {"P95_ms": None, "P99_ms": None, "cumple": False}
    p95 = _buscar(datos, "p95TotalMs")
    p99 = _buscar(datos, "p99TotalMs")
    _, umbral_p95, umbral_p99 = _UMBRAL["NFR-02"]
    return {
        "P95_ms": p95,
        "P99_ms": p99,
        "cumple": (
            p95 is not None
            and p99 is not None
            and p95 <= umbral_p95
            and p99 <= umbral_p99
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duracion", type=int, default=60)
    parser.add_argument("--muestras", type=int, default=10)
    parser.add_argument(
        "--rps", type=int, default=20, help="Tasa de llegada de la prueba de carga"
    )
    args = parser.parse_args()

    EVIDENCIA.mkdir(parents=True, exist_ok=True)
    if not _salud_api():
        print(
            "La API no responde en http://127.0.0.1:8000/health. "
            "Arranca el stack: docker compose up -d --build"
        )
        return 2

    fecha = datetime.now(UTC).strftime("%Y-%m-%d")
    py = sys.executable
    resultados: dict[str, dict] = {"fecha": fecha, "modo": "simulado"}

    print("== Seed de carga ==")
    resultados["seed"] = _ejecutar(
        [py, "scripts/seed_carga.py", "--reset"],
        EVIDENCIA / "nfr-e3-seed.md",
    )

    print(f"== NFR-01/NFR-04: prueba de carga {args.rps} RPS x {args.duracion} s ==")
    resultados["NFR-01_NFR-04"] = _ejecutar(
        [
            py,
            "scripts/load_test.py",
            "--rps",
            str(args.rps),
            "--duration",
            str(args.duracion),
            "--confirm-ratio",
            "0.05",
            "--json-out",
            str(EVIDENCIA / "nfr-e3-carga.json"),
            "--md-out",
            str(EVIDENCIA / "nfr-e3-carga.md"),
        ],
        EVIDENCIA / "nfr-e3-carga.md",
    )
    resultados["NFR-01"] = _extraer_nfr01_04(
        resultados["NFR-01_NFR-04"]["stdout"]
    )

    print("== NFR-02: latencia del asistente (simulado) ==")
    resultados["NFR-02_corrida"] = _ejecutar(
        [
            py,
            "scripts/assistant_latency.py",
            "--mode",
            "simulado",
            "--samples",
            "20",
            "--json-out",
            str(EVIDENCIA / "nfr-e3-asistente.json"),
            "--md-out",
            str(EVIDENCIA / "nfr-e3-asistente.md"),
        ],
        EVIDENCIA / "nfr-e3-asistente.md",
    )
    resultados["NFR-02"] = _extraer_nfr02(resultados["NFR-02_corrida"]["stdout"])

    print(f"== NFR-03: latencia de extraccion ({args.muestras} soportes) ==")
    resultados["NFR-03"] = asyncio.run(_medir_nfr03(args.muestras))

    print("== NFR-06: resiliencia LLM ==")
    resultados["NFR-06"] = _ejecutar(
        [
            py,
            "scripts/resilience/nfr06_llm.py",
            "--json-out",
            str(EVIDENCIA / "nfr-e3-resiliencia.json"),
        ],
        EVIDENCIA / "nfr-e3-resiliencia.md",
    )

    print("== NFR-11: concurrencia ==")
    resultados["NFR-11"] = _ejecutar(
        [
            py,
            "scripts/concurrency/nfr11_confirmaciones.py",
            "--json-out",
            str(EVIDENCIA / "nfr-e3-concurrencia.json"),
            "--md-out",
            str(EVIDENCIA / "nfr-e3-concurrencia.md"),
        ],
        EVIDENCIA / "nfr-e3-concurrencia.md",
    )

    resultados["no_medidos"] = {
        "NFR-05": "Disponibilidad mensual: medición operativa de ventana.",
        "NFR-07": "RPO/RTO: simulacro de restauración operativo.",
        "NFR-08": (
            "Exactitud de extracción: requiere set etiquetado de 50 soportes."
        ),
        "NFR-09": "Fundamentación RAG: requiere set de referencia evaluado.",
        "NFR-10": (
            "TLS/AES: configuración operativa; "
            "aislamiento verificado por pytest."
        ),
    }

    (EVIDENCIA / "nfr-e3.json").write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )

    tabla = ["| NFR | Métrica | Resultado |", "| :--- | :--- | :--- |"]
    for nfr in ("NFR-01", "NFR-02", "NFR-03"):
        datos = resultados.get(nfr, {})
        if isinstance(datos, dict) and datos.get("P95_ms") is not None:
            cumple = "✅ cumple" if datos.get("cumple") else "❌ no cumple"
            tabla.append(
                f"| {nfr} | {_UMBRAL[nfr][0]} | "
                f"P95 {datos['P95_ms']} ms, P99 {datos['P99_ms']} ms — {cumple} |"
            )
    nfr01 = resultados.get("NFR-01", {})
    if nfr01.get("tasa_5xx") is not None:
        cumple04 = (
            "✅ cumple" if float(nfr01["tasa_5xx"]) <= 0.5 else "❌ no cumple"
        )
        tabla.append(
            f"| NFR-04 | tasa 5xx <= 0,5 % | "
            f"tasa 5xx {nfr01['tasa_5xx']} — {cumple04} |"
        )
    for nfr in ("NFR-06", "NFR-11"):
        corrida = resultados.get(nfr, {})
        if isinstance(corrida, dict) and "exit" in corrida:
            cumple = "✅ cumple" if corrida["exit"] == 0 else "❌ no cumple"
            tabla.append(
                f"| {nfr} | script versionado exit 0 | "
                f"exit {corrida['exit']} — {cumple} |"
            )
    for nfr, razon in resultados["no_medidos"].items():
        tabla.append(f"| {nfr} | — | no medido: {razon} |")

    resumen = (
        f"# Mediciones NFR — Entregable 3\n\n"
        f"**Fecha**: {fecha} · **Modo**: simulado · **Stack**: rama entregable-3\n\n"
        + "\n".join(tabla)
        + "\n\nLas salidas completas por script están en `nfr-e3-*.md` y el "
        "consolidado en `nfr-e3.json`. Comando de reproducción:\n\n"
        "```bash\n"
        f"{Path(sys.argv[0]).name} --duracion {args.duracion} "
        f"--muestras {args.muestras} --rps {args.rps}\n```\n"
    )
    (EVIDENCIA / "nfr-e3-resumen.md").write_text(resumen, encoding="utf-8")
    print("\n".join(tabla))
    print(f"\nResumen: {EVIDENCIA / 'nfr-e3-resumen.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
