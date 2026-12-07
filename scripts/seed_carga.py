"""Siembra la base mínima de la medición de carga (C12).

Genera exactamente 50 ESAL, 100 Convenios y 500 Gastos (300 Confirmados y 200
Propuestos) con un manifiesto reproducible en `evidence/e2/carga-seed.json`.
No crea reglas de negocio: usa el glosario y los modelos de `data-model.md`.

Uso:
    .venv\\Scripts\\python.exe scripts/seed_carga.py --reset
    .venv\\Scripts\\python.exe scripts/seed_carga.py
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

_RAIZ = Path(__file__).resolve().parents[1]
if str(_RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(_RAIZ / "src"))

from sqlalchemy import delete, select  # noqa: E402

from financia.contexts.ejecucion_gastos.infrastructure.models import (  # noqa: E402
    GastoModel,
    SoporteModel,
)
from financia.contexts.gestion_fondos.infrastructure.models import (  # noqa: E402
    ConvenioModel,
    DonanteModel,
    RubroModel,
)
from financia.contexts.identidad_auditoria.infrastructure.models import (  # noqa: E402
    OrganizacionModel,
    RegistroAuditoriaModel,
    UsuarioModel,
)
from financia.shared.domain.ids import ahora_utc  # noqa: E402
from financia.shared.domain.nit import digito_verificacion  # noqa: E402
from financia.shared.infrastructure.db import (  # noqa: E402
    cerrar_engine,
    crear_engine,
)
from financia.shared.infrastructure.models import (  # noqa: E402
    IdempotencyKeyModel,
    OutboxEventoModel,
)
from financia.shared.infrastructure.schema import (  # noqa: E402
    crear_esquema,
    crear_sessionmaker,
)

ESAL = 50
CONVENIOS_TOTALES = 100
GASTOS_TOTALES = 500
CONVENIOS_POR_ESAL = CONVENIOS_TOTALES // ESAL
GASTOS_POR_CONVENIO = GASTOS_TOTALES // CONVENIOS_TOTALES
CONFIRMADOS_POR_CONVENIO = 3
PROPUESTOS_POR_CONVENIO = GASTOS_POR_CONVENIO - CONFIRMADOS_POR_CONVENIO
MONTO_CONVENIO = Decimal("10000000.00")
TOPE_RUBRO = Decimal("5000000.00")
VALOR_GASTO = Decimal("100000.00")
PREFIJO_ESAL = "ESAL Carga "


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        url = dotenv_values(_RAIZ / ".env").get("DATABASE_URL")
    if not url:
        raise RuntimeError("Define DATABASE_URL o crea .env a partir de .env.example")
    return url.replace("@db:", "@localhost:")


def _id(*partes: object) -> UUID:
    return uuid5(NAMESPACE_URL, "financia/carga/" + "/".join(map(str, partes)))


def _nit(indice: int) -> str:
    numero = f"{900000000 + indice:09d}"
    return f"{numero}{digito_verificacion(numero)}"


async def _limpiar(session, organizacion_ids: list[UUID]) -> None:
    """Borra solo el conjunto de carga; nunca toca los datos de demostración."""

    if not organizacion_ids:
        return
    await session.execute(
        delete(SoporteModel).where(
            SoporteModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(GastoModel).where(
            GastoModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(RubroModel).where(
            RubroModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(ConvenioModel).where(
            ConvenioModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(DonanteModel).where(
            DonanteModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(RegistroAuditoriaModel).where(
            RegistroAuditoriaModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(OutboxEventoModel).where(
            OutboxEventoModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(IdempotencyKeyModel).where(
            IdempotencyKeyModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(UsuarioModel).where(
            UsuarioModel.organizacion_id.in_(organizacion_ids)
        )
    )
    await session.execute(
        delete(OrganizacionModel).where(
            OrganizacionModel.id.in_(organizacion_ids)
        )
    )


def _manifest_vacio() -> dict:
    return {
        "esal": ESAL,
        "convenios": CONVENIOS_TOTALES,
        "gastos": GASTOS_TOTALES,
        "confirmados": CONVENIOS_TOTALES * CONFIRMADOS_POR_CONVENIO,
        "propuestos": CONVENIOS_TOTALES * PROPUESTOS_POR_CONVENIO,
        "organizaciones": [],
    }


async def sembrar(*, reset: bool) -> dict:
    engine = crear_engine(_database_url())
    try:
        await crear_esquema(engine)
        fabrica = crear_sessionmaker(engine)
        async with fabrica() as session:
            existentes = list(
                (
                    await session.execute(
                        select(OrganizacionModel.id).where(
                            OrganizacionModel.nombre.like(PREFIJO_ESAL + "%")
                        )
                    )
                ).scalars()
            )
            if reset:
                await _limpiar(session, existentes)
                await session.commit()
                existentes = []
            elif existentes:
                return await _manifiesto_existente(session, existentes)

            hoy = date.today()
            inicio = date(hoy.year, 1, 1)
            fin = date(hoy.year, 12, 31)
            fecha_soporte = min(date(hoy.year, 6, 15), hoy)
            if fecha_soporte < inicio:
                fecha_soporte = inicio
            creado_at = ahora_utc()

            organizaciones: list[OrganizacionModel] = []
            usuarios: list[UsuarioModel] = []
            donantes: list[DonanteModel] = []
            convenios: list[ConvenioModel] = []
            rubros: list[RubroModel] = []
            gastos: list[GastoModel] = []
            soportes_by_gasto: list[SoporteModel] = []
            manifest = _manifest_vacio()

            for indice_esal in range(ESAL):
                org_id = _id("org", indice_esal)
                usuario_id = _id("usuario", indice_esal)
                donante_id = _id("donante", indice_esal)
                nombre_esal = f"{PREFIJO_ESAL}{indice_esal + 1:02d}"

                organizaciones.append(
                    OrganizacionModel(
                        id=org_id, nombre=nombre_esal, created_at=creado_at
                    )
                )
                usuarios.append(
                    UsuarioModel(
                        id=usuario_id,
                        organizacion_id=org_id,
                        nombre=f"Usuario Carga {indice_esal + 1:02d}",
                        email=f"carga{indice_esal + 1:02d}@semilla.example",
                        rol="tesorero",
                        activo=True,
                        created_at=creado_at,
                    )
                )
                donantes.append(
                    DonanteModel(
                        id=donante_id,
                        organizacion_id=org_id,
                        nit=_nit(indice_esal),
                        razon_social=f"Donante Carga {indice_esal + 1:02d}",
                        tipo_donante="Empresa",
                        created_at=creado_at,
                        created_by=usuario_id,
                    )
                )

                org_manifest = {
                    "id": str(org_id),
                    "nombre": nombre_esal,
                    "usuarioId": str(usuario_id),
                    "convenios": [],
                }
                for indice_convenio in range(CONVENIOS_POR_ESAL):
                    global_conv = indice_esal * CONVENIOS_POR_ESAL + indice_convenio
                    convenio_id = _id("convenio", global_conv)
                    rubro_mat_id = _id("rubro", global_conv, "MAT")
                    rubro_tra_id = _id("rubro", global_conv, "TRA")
                    nombre_convenio = (
                        f"Convenio Carga {global_conv + 1:03d}"
                    )
                    convenios.append(
                        ConvenioModel(
                            id=convenio_id,
                            organizacion_id=org_id,
                            donante_id=donante_id,
                            nombre=nombre_convenio,
                            monto=MONTO_CONVENIO,
                            vigencia_inicio=inicio,
                            vigencia_fin=fin,
                            porcentaje_administrativo=Decimal("0.1000"),
                            ejecutado_administrativo=Decimal("0.00"),
                            # Tres Gastos confirmados por Convenio (AD-06).
                            version=CONFIRMADOS_POR_CONVENIO,
                            created_at=creado_at,
                            created_by=usuario_id,
                        )
                    )
                    rubros.extend(
                        [
                            RubroModel(
                                id=rubro_mat_id,
                                organizacion_id=org_id,
                                convenio_id=convenio_id,
                                codigo="MAT",
                                nombre="Materiales",
                                tope=TOPE_RUBRO,
                                ejecutado=VALOR_GASTO
                                * CONFIRMADOS_POR_CONVENIO,
                            ),
                            RubroModel(
                                id=rubro_tra_id,
                                organizacion_id=org_id,
                                convenio_id=convenio_id,
                                codigo="TRA",
                                nombre="Transporte",
                                tope=TOPE_RUBRO,
                                ejecutado=Decimal("0.00"),
                            ),
                        ]
                    )
                    conv_manifest = {
                        "id": str(convenio_id),
                        "nombre": nombre_convenio,
                        "rubros": [
                            {"id": str(rubro_mat_id), "codigo": "MAT"},
                            {"id": str(rubro_tra_id), "codigo": "TRA"},
                        ],
                        "gastos": [],
                    }
                    for indice_gasto in range(GASTOS_POR_CONVENIO):
                        global_gasto = (
                            global_conv * GASTOS_POR_CONVENIO + indice_gasto
                        )
                        gasto_id = _id("gasto", global_gasto)
                        confirmado = indice_gasto < CONFIRMADOS_POR_CONVENIO
                        contenido = (
                            f"%PDF-1.4 soporte de carga {global_gasto:04d}"
                        ).encode()
                        soportes_by_gasto.append(
                            SoporteModel(
                                id=_id("soporte", global_gasto),
                                organizacion_id=org_id,
                                gasto_id=gasto_id,
                                nombre_archivo=f"soporte-{global_gasto:04d}.pdf",
                                content_type="application/pdf",
                                tamano_bytes=len(contenido),
                                hash_sha256=hashlib.sha256(
                                    contenido
                                ).hexdigest(),
                                contenido=contenido,
                                created_at=creado_at,
                            )
                        )
                        gastos.append(
                            GastoModel(
                                id=gasto_id,
                                organizacion_id=org_id,
                                convenio_id=convenio_id,
                                rubro_id=rubro_mat_id,
                                propuesta_id=None,
                                valor=VALOR_GASTO,
                                fecha_soporte=fecha_soporte,
                                proveedor_nombre=(
                                    f"Proveedor Carga {global_gasto:04d}"
                                ),
                                proveedor_nit=_nit(global_gasto % 50),
                                es_administrativo=False,
                                estado=(
                                    "Confirmado" if confirmado else "Propuesto"
                                ),
                                motivo_anulacion=None,
                                confirmado_at=(
                                    creado_at if confirmado else None
                                ),
                                confirmado_por=(
                                    usuario_id if confirmado else None
                                ),
                                anulado_at=None,
                                anulado_por=None,
                                created_at=creado_at,
                                created_by=usuario_id,
                            )
                        )
                        conv_manifest["gastos"].append(
                            {
                                "id": str(gasto_id),
                                "estado": (
                                    "Confirmado" if confirmado else "Propuesto"
                                ),
                                "rubroId": str(rubro_mat_id),
                            }
                        )
                    org_manifest["convenios"].append(conv_manifest)
                manifest["organizaciones"].append(org_manifest)

            # Se vacía por dependencia física para que PostgreSQL reciba las
            # filas padre antes de las hijas, sin depender del orden del UoW.
            session.add_all(organizaciones)
            await session.flush()
            session.add_all(usuarios)
            await session.flush()
            session.add_all(donantes)
            await session.flush()
            session.add_all(convenios)
            await session.flush()
            session.add_all(rubros)
            await session.flush()
            session.add_all(gastos)
            await session.flush()
            session.add_all(soportes_by_gasto)
            await session.flush()
            await session.commit()
            manifest["generadoAt"] = ahora_utc().isoformat()
            manifest["fechaSoporte"] = fecha_soporte.isoformat()
            return manifest
    finally:
        await cerrar_engine(engine)


async def _manifiesto_existente(session, organizacion_ids: list[UUID]) -> dict:
    """Reconstruye el manifiesto si la carga ya existe (sin duplicar)."""

    manifest = _manifest_vacio()
    gastos = list(
        (
            await session.execute(
                select(GastoModel).where(
                    GastoModel.organizacion_id.in_(organizacion_ids)
                )
            )
        ).scalars()
    )
    convenios = list(
        (
            await session.execute(
                select(ConvenioModel).where(
                    ConvenioModel.organizacion_id.in_(organizacion_ids)
                )
            )
        ).scalars()
    )
    rubros = list(
        (
            await session.execute(
                select(RubroModel).where(
                    RubroModel.organizacion_id.in_(organizacion_ids)
                )
            )
        ).scalars()
    )
    usuarios = list(
        (
            await session.execute(
                select(UsuarioModel).where(
                    UsuarioModel.organizacion_id.in_(organizacion_ids)
                )
            )
        ).scalars()
    )
    orgs = list(
        (
            await session.execute(
                select(OrganizacionModel)
                .where(OrganizacionModel.id.in_(organizacion_ids))
                .order_by(OrganizacionModel.nombre)
            )
        ).scalars()
    )
    conv_por_org: dict[UUID, list[ConvenioModel]] = {}
    for convenio in convenios:
        conv_por_org.setdefault(convenio.organizacion_id, []).append(convenio)
    rubros_por_conv: dict[UUID, list[RubroModel]] = {}
    for rubro in rubros:
        rubros_por_conv.setdefault(rubro.convenio_id, []).append(rubro)
    gastos_por_conv: dict[UUID, list[GastoModel]] = {}
    for gasto in gastos:
        gastos_por_conv.setdefault(gasto.convenio_id, []).append(gasto)
    usuario_por_org = {usuario.organizacion_id: usuario for usuario in usuarios}

    for org in orgs:
        org_manifest = {
            "id": str(org.id),
            "nombre": org.nombre,
            "usuarioId": str(usuario_por_org[org.id].id),
            "convenios": [],
        }
        for convenio in sorted(
            conv_por_org.get(org.id, []), key=lambda item: item.nombre
        ):
            conv_manifest = {
                "id": str(convenio.id),
                "nombre": convenio.nombre,
                "rubros": [
                    {"id": str(rubro.id), "codigo": rubro.codigo}
                    for rubro in sorted(
                        rubros_por_conv[convenio.id],
                        key=lambda item: item.codigo,
                    )
                ],
                "gastos": [
                    {
                        "id": str(gasto.id),
                        "estado": gasto.estado,
                        "rubroId": (
                            str(gasto.rubro_id) if gasto.rubro_id else None
                        ),
                    }
                    for gasto in gastos_por_conv[convenio.id]
                ],
            }
            org_manifest["convenios"].append(conv_manifest)
        manifest["organizaciones"].append(org_manifest)
    todos = [
        gasto
        for org in manifest["organizaciones"]
        for conv in org["convenios"]
        for gasto in conv["gastos"]
    ]
    manifest["confirmados"] = sum(
        1 for gasto in todos if gasto["estado"] == "Confirmado"
    )
    manifest["propuestos"] = sum(
        1 for gasto in todos if gasto["estado"] == "Propuesto"
    )
    manifest["generadoAt"] = "existente"
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Borra el conjunto de carga previo y lo vuelve a sembrar.",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=_RAIZ / "evidence" / "e2" / "carga-seed.json",
        help="Manifiesto reproducible para scripts/load_test.py.",
    )
    args = parser.parse_args()

    manifest = asyncio.run(sembrar(reset=args.reset))
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    try:
        manifest_visible = str(
            args.manifest.resolve().relative_to(_RAIZ)
        )
    except ValueError:
        manifest_visible = str(args.manifest)
    resumen = {
        "esal": len(manifest["organizaciones"]),
        "convenios": sum(
            len(org["convenios"]) for org in manifest["organizaciones"]
        ),
        "gastos": sum(
            len(conv["gastos"])
            for org in manifest["organizaciones"]
            for conv in org["convenios"]
        ),
        "manifest": manifest_visible,
    }
    print("Seed de carga C12 aplicado:")
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
