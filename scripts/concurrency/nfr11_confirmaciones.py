"""Prueba de concurrencia de la Confirmación (NFR-11, AD-06).

Crea un Rubro con saldo para exactamente 10 Gastos de COP 100.000,00, prepara
50 Gastos Propuestos imputados a ese Rubro y dispara las 50 Confirmaciones a la
vez. Verifica 10 aceptadas, 40 rechazadas con SOBRE_EJECUCION, saldo final 0,
versión 10 y 10 eventos GastoConfirmado.

Uso:
    .venv\\Scripts\\python.exe scripts/concurrency/nfr11_confirmaciones.py
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from sqlalchemy import func, select

_RAIZ = Path(__file__).resolve().parents[2]
if str(_RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(_RAIZ / "src"))

from financia.contexts.identidad_auditoria.infrastructure.models import (  # noqa: E402
    RegistroAuditoriaModel,
)
from financia.shared.domain.nit import digito_verificacion  # noqa: E402
from financia.shared.infrastructure.db import (  # noqa: E402
    cerrar_engine,
    crear_engine,
)
from financia.shared.infrastructure.models import (  # noqa: E402
    OutboxEventoModel,
)
from financia.shared.infrastructure.schema import crear_sessionmaker  # noqa: E402

_JSON_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "nfr11-concurrencia.json"
_MD_POR_DEFECTO = _RAIZ / "evidence" / "e2" / "nfr11-concurrencia.md"
_CONFIRMACIONES = 50
_SALDO_PARA = 10
_VALOR = "100000.00"
_TOPE = "1000000.00"


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        url = dotenv_values(_RAIZ / ".env").get("DATABASE_URL")
    if not url:
        raise RuntimeError("Define DATABASE_URL o crea .env")
    return url.replace("@db:", "@localhost:")


def _nit(numero: str) -> str:
    return f"{numero}{digito_verificacion(numero)}"


def percentil(valores: list[float], q: float) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    import math

    indice = max(0, math.ceil(q * len(ordenados)) - 1)
    return round(ordenados[min(indice, len(ordenados) - 1)], 2)


def _cabeceras(organizacion_id: UUID, usuario_id: UUID) -> dict[str, str]:
    return {
        "X-Organizacion-Id": str(organizacion_id),
        "X-User-Id": str(usuario_id),
        "X-Rol": "tesorero",
    }


async def _crear_base(cliente: httpx.AsyncClient, headers: dict[str, str]) -> dict:
    donante = await cliente.post(
        "/api/v1/donantes",
        headers=headers,
        json={
            "nit": _nit("901234567"),
            "razonSocial": "Donante NFR-11",
            "tipoDonante": "Empresa",
        },
    )
    if donante.status_code != 201:
        raise RuntimeError(
            f"No se creó el Donante: {donante.status_code} {donante.text}"
        )
    convenio = await cliente.post(
        "/api/v1/convenios",
        headers=headers,
        json={
            "donanteId": donante.json()["id"],
            "nombre": "Convenio NFR-11",
            "monto": _TOPE,
            "vigenciaInicio": "2026-01-01",
            "vigenciaFin": "2026-12-31",
            "porcentajeAdministrativo": 0.1,
            "rubros": [
                {"codigo": "MAT", "nombre": "Materiales", "tope": _TOPE}
            ],
        },
    )
    if convenio.status_code != 201:
        raise RuntimeError(
            f"No se creó el Convenio: {convenio.status_code} {convenio.text}"
        )
    return convenio.json()


async def _crear_gasto(
    cliente: httpx.AsyncClient,
    headers: dict[str, str],
    *,
    convenio_id: str,
    rubro_id: str,
    indice: int,
) -> dict:
    respuesta = await cliente.post(
        "/api/v1/gastos",
        headers=headers,
        data={
            "convenioId": convenio_id,
            "rubroId": rubro_id,
            "valor": _VALOR,
            "fechaSoporte": "2026-06-15",
            "proveedorNombre": f"Proveedor NFR-11 {indice:02d}",
            "proveedorNit": _nit(f"{830000000 + indice:09d}"),
            "esAdministrativo": "false",
        },
        files={
            "soporte": (
                f"factura-nfr11-{indice:02d}.pdf",
                f"%PDF-1.4 soporte NFR-11 {indice:02d}".encode(),
                "application/pdf",
            )
        },
    )
    if respuesta.status_code != 201:
        raise RuntimeError(
            f"No se creó el Gasto {indice}: "
            f"{respuesta.status_code} {respuesta.text}"
        )
    return respuesta.json()


async def _conteos_base(organizacion_id: UUID) -> dict[str, int]:
    engine = crear_engine(_database_url())
    try:
        fabrica = crear_sessionmaker(engine)
        async with fabrica() as session:
            eventos = await session.scalar(
                select(func.count())
                .select_from(OutboxEventoModel)
                .where(
                    OutboxEventoModel.organizacion_id == organizacion_id,
                    OutboxEventoModel.event_type == "GastoConfirmado",
                )
            )
            auditorias = await session.scalar(
                select(func.count())
                .select_from(RegistroAuditoriaModel)
                .where(
                    RegistroAuditoriaModel.organizacion_id == organizacion_id,
                    RegistroAuditoriaModel.accion == "confirmar_gasto",
                )
            )
            return {
                "eventosGastoConfirmado": int(eventos or 0),
                "auditoriasConfirmacion": int(auditorias or 0),
            }
    finally:
        await cerrar_engine(engine)


async def ejecutar(base_url: str) -> dict:
    organizacion_id = uuid4()
    usuario_id = uuid4()
    headers = _cabeceras(organizacion_id, usuario_id)
    async with httpx.AsyncClient(base_url=base_url, timeout=120.0) as cliente:
        convenio = await _crear_base(cliente, headers)
        rubro = convenio["rubros"][0]
        gastos = [
            await _crear_gasto(
                cliente,
                headers,
                convenio_id=convenio["id"],
                rubro_id=rubro["id"],
                indice=indice,
            )
            for indice in range(_CONFIRMACIONES)
        ]

        evento = asyncio.Event()
        inicio = time.perf_counter()
        marcas: list[float] = []

        async def confirmar(indice: int) -> dict:
            await evento.wait()
            t0 = time.perf_counter()
            marcas.append(t0)
            try:
                respuesta = await cliente.post(
                    f"/api/v1/gastos/{gastos[indice]['id']}/confirmacion",
                    headers={
                        **headers,
                        "Idempotency-Key": f"nfr11-{indice:02d}",
                    },
                    json={"rubroId": rubro["id"]},
                )
                latencia = (time.perf_counter() - t0) * 1000
                cuerpo = None
                try:
                    cuerpo = respuesta.json()
                except ValueError:
                    cuerpo = {"cuerpo": respuesta.text[:200]}
                return {
                    "indice": indice,
                    "estado": respuesta.status_code,
                    "latenciaMs": latencia,
                    "codigo": (
                        cuerpo.get("codigo")
                        if isinstance(cuerpo, dict)
                        else None
                    ),
                    "detalle": (
                        cuerpo.get("detail")
                        if isinstance(cuerpo, dict)
                        else None
                    ),
                }
            except Exception as exc:  # noqa: BLE001
                return {
                    "indice": indice,
                    "estado": 0,
                    "latenciaMs": (time.perf_counter() - t0) * 1000,
                    "codigo": None,
                    "detalle": f"{type(exc).__name__}: {exc}",
                }

        tareas = [
            asyncio.create_task(confirmar(indice))
            for indice in range(_CONFIRMACIONES)
        ]
        await asyncio.sleep(0.1)
        evento.set()
        respuestas = await asyncio.gather(*tareas)
        fin = time.perf_counter()

        saldo = await cliente.get(
            f"/api/v1/convenios/{convenio['id']}/rubros/{rubro['id']}/saldo",
            headers=headers,
        )
        if saldo.status_code != 200:
            raise RuntimeError(f"No se consultó el saldo: {saldo.text}")
        datos_saldo = saldo.json()

    conteos = await _conteos_base(organizacion_id)
    aceptadas = [r for r in respuestas if r["estado"] == 200]
    rechazadas = [r for r in respuestas if r["estado"] != 200]
    codigos = Counter(r["codigo"] for r in respuestas)
    skew_ms = (max(marcas) - min(marcas)) * 1000 if marcas else None
    asserts = {
        "aceptadas10": len(aceptadas) == _SALDO_PARA,
        "rechazadas40": len(rechazadas) == _CONFIRMACIONES - _SALDO_PARA,
        "todasRechazadas409": all(r["estado"] == 409 for r in rechazadas),
        "todasSobreEjecucion": all(
            r["codigo"] == "SOBRE_EJECUCION" for r in rechazadas
        ),
        "saldoFinalCero": datos_saldo["saldoDisponible"] == "0.00",
        "ejecutadoIgualTope": datos_saldo["ejecutado"] == _TOPE,
        "version10": datos_saldo["version"] == 10,
        "eventos10": conteos["eventosGastoConfirmado"] == _SALDO_PARA,
        "auditorias10": conteos["auditoriasConfirmacion"] == _SALDO_PARA,
        "sin5xx": all(r["estado"] < 500 for r in respuestas),
    }
    return {
        "inicio": datetime.now(UTC).isoformat(),
        "baseUrl": base_url,
        "organizacionId": str(organizacion_id),
        "convenioId": convenio["id"],
        "rubroId": rubro["id"],
        "configuracion": {
            "confirmacionesSimultaneas": _CONFIRMACIONES,
            "saldoPara": _SALDO_PARA,
            "valorGasto": _VALOR,
            "topeRubro": rubro["tope"],
        },
        "duracionTotalS": round(fin - inicio, 3),
        "skewInicioMs": round(skew_ms, 3) if skew_ms is not None else None,
        "aceptadas": len(aceptadas),
        "rechazadas": len(rechazadas),
        "codigos": dict(codigos),
        "latenciaMs": {
            "p50": percentil([r["latenciaMs"] for r in respuestas], 0.50),
            "p95": percentil([r["latenciaMs"] for r in respuestas], 0.95),
            "p99": percentil([r["latenciaMs"] for r in respuestas], 0.99),
            "max": round(max(r["latenciaMs"] for r in respuestas), 2),
        },
        "saldoFinal": datos_saldo,
        "conteos": conteos,
        "asserts": asserts,
        "muestraRechazo": next(
            (r for r in rechazadas if r["codigo"] == "SOBRE_EJECUCION"), None
        ),
        "respuestas": [
            {
                "indice": r["indice"],
                "estado": r["estado"],
                "codigo": r["codigo"],
                "latenciaMs": round(r["latenciaMs"], 2),
            }
            for r in respuestas
        ],
    }


def _markdown(resultado: dict) -> str:
    filas = [
        "# NFR-11 — Concurrencia de Confirmaciones (C12)",
        "",
        f"**Fecha:** {resultado['inicio']}  ",
        f"**Base URL:** `{resultado['baseUrl']}`  ",
        f"**Organización:** `{resultado['organizacionId']}`  ",
        f"**Rubro:** `{resultado['rubroId']}`  ",
        "",
        "## Preparación",
        "",
        "| Dato | Valor |",
        "| :--- | ---: |",
        f"| Confirmaciones simultáneas | "
        f"{resultado['configuracion']['confirmacionesSimultaneas']} |",
        f"| Saldo del Rubro para | {resultado['configuracion']['saldoPara']} "
        "Gastos |",
        f"| Valor de cada Gasto | {resultado['configuracion']['valorGasto']} |",
        f"| Tope del Rubro | {resultado['configuracion']['topeRubro']} |",
        f"| Desfase máximo de arranque | {resultado['skewInicioMs']} ms |",
        "",
        "## Resultado",
        "",
        "| Métrica | Valor |",
        "| :--- | ---: |",
        f"| Aceptadas (200) | {resultado['aceptadas']} |",
        f"| Rechazadas | {resultado['rechazadas']} |",
        f"| Códigos | {json.dumps(resultado['codigos'], ensure_ascii=False)} |",
        f"| Saldo final | {resultado['saldoFinal']['saldoDisponible']} |",
        f"| Ejecutado | {resultado['saldoFinal']['ejecutado']} |",
        f"| Versión del Convenio | {resultado['saldoFinal']['version']} |",
        f"| Eventos GastoConfirmado | "
        f"{resultado['conteos']['eventosGastoConfirmado']} |",
        f"| Auditorías confirmar_gasto | "
        f"{resultado['conteos']['auditoriasConfirmacion']} |",
        f"| P50 / P95 / P99 | {resultado['latenciaMs']['p50']} / "
        f"{resultado['latenciaMs']['p95']} / {resultado['latenciaMs']['p99']} ms |",
        "",
        "## Aserciones",
        "",
        "| Aserción | Resultado |",
        "| :--- | :--- |",
    ]
    for nombre, valor in resultado["asserts"].items():
        filas.append(f"| `{nombre}` | {'PASS' if valor else 'FAIL'} |")
    filas.extend(
        [
            "",
            "## Veredicto",
            "",
            (
                "**PASS.** 10 Confirmaciones aceptadas y 40 rechazadas con "
                "`SOBRE_EJECUCION`; el Rubro no quedó negativo."
                if all(resultado["asserts"].values())
                else "**FAIL.** Revisar el JSON y los rechazos inesperados."
            ),
            "",
        ]
    )
    return "\n".join(filas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--json-out", type=Path, default=_JSON_POR_DEFECTO)
    parser.add_argument("--md-out", type=Path, default=_MD_POR_DEFECTO)
    args = parser.parse_args()
    resultado = asyncio.run(ejecutar(args.base_url.rstrip("/")))
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    args.md_out.write_text(_markdown(resultado), encoding="utf-8")
    resumen = {
        "aceptadas": resultado["aceptadas"],
        "rechazadas": resultado["rechazadas"],
        "codigos": resultado["codigos"],
        "saldoDisponible": resultado["saldoFinal"]["saldoDisponible"],
        "version": resultado["saldoFinal"]["version"],
        "eventos": resultado["conteos"]["eventosGastoConfirmado"],
        "asserts": resultado["asserts"],
    }
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return 0 if all(resultado["asserts"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
