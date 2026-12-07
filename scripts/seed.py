"""Seed de demostración de FinancIA (C4).

Siembra una ESAL, dos Donantes con NIT válido, dos Convenios (uno vigente y uno
vencido), cuatro Rubros, un Gasto Confirmado con su Soporte y saldos
coherentes. Es idempotente por el identificador fijo de la organización.

Uso:
    .venv\\Scripts\\python.exe scripts/seed.py
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

_RAIZ = Path(__file__).resolve().parents[1]
if str(_RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(_RAIZ / "src"))

from sqlalchemy import select  # noqa: E402

from financia.contexts.ejecucion_gastos.domain.estado_gasto import (  # noqa: E402
    EstadoGasto,
)
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto  # noqa: E402
from financia.contexts.ejecucion_gastos.domain.imputacion import (  # noqa: E402
    Imputacion,
)
from financia.contexts.ejecucion_gastos.domain.soporte import (  # noqa: E402
    DocumentoSoporte,
    Proveedor,
)
from financia.contexts.ejecucion_gastos.infrastructure.repositories import (  # noqa: E402
    GastoSqlAlchemyRepository,
)
from financia.contexts.gestion_fondos.domain.convenio import Convenio  # noqa: E402
from financia.contexts.gestion_fondos.domain.dinero import Dinero  # noqa: E402
from financia.contexts.gestion_fondos.domain.donante import Donante  # noqa: E402
from financia.contexts.gestion_fondos.domain.nit import NIT  # noqa: E402
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (  # noqa: E402
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro  # noqa: E402
from financia.contexts.gestion_fondos.infrastructure.repositories import (  # noqa: E402
    ConvenioSqlAlchemyRepository,
    DonanteSqlAlchemyRepository,
)
from financia.contexts.identidad_auditoria.domain.organizacion import (  # noqa: E402
    Organizacion,
)
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (  # noqa: E402
    ActorTipo,
    RegistroAuditoria,
)
from financia.contexts.identidad_auditoria.domain.usuario import (  # noqa: E402
    Rol,
    Usuario,
)
from financia.contexts.identidad_auditoria.infrastructure.models import (  # noqa: E402
    OrganizacionModel,
)
from financia.contexts.identidad_auditoria.infrastructure.repositories import (  # noqa: E402
    AuditoriaSqlAlchemyRepository,
    OrganizacionSqlAlchemyRepository,
    UsuarioSqlAlchemyRepository,
)
from financia.shared.domain.ids import ahora_utc  # noqa: E402
from financia.shared.infrastructure.db import (  # noqa: E402
    cerrar_engine,
    crear_engine,
)
from financia.shared.infrastructure.schema import (  # noqa: E402
    crear_esquema,
    crear_sessionmaker,
)

# Identificadores estables para que el seed sea reproducible.
ORG_ID = UUID("11111111-1111-1111-1111-111111111111")
USUARIO_ID = UUID("22222222-2222-2222-2222-222222222222")
DONANTE_1_ID = UUID("33333333-3333-3333-3333-333333333333")
DONANTE_2_ID = UUID("44444444-4444-4444-4444-444444444444")
CONVENIO_1_ID = UUID("55555555-5555-5555-5555-555555555555")
CONVENIO_2_ID = UUID("66666666-6666-6666-6666-666666666666")
RUBRO_MAT_1_ID = UUID("77777777-7777-7777-7777-777777777777")
RUBRO_TRA_1_ID = UUID("88888888-8888-8888-8888-888888888888")
RUBRO_MAT_2_ID = UUID("99999999-9999-9999-9999-999999999999")
RUBRO_CAP_2_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
GASTO_ID = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL")
    if not url:
        from dotenv import dotenv_values

        valores = dotenv_values(_RAIZ / ".env")
        url = valores.get("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Define DATABASE_URL o crea .env a partir de .env.example"
        )
    # En el host, el servicio de Compose se llama db; en local se publica en
    # localhost. No se imprime la cadena de conexión.
    return url.replace("@db:", "@localhost:")


async def sembrar() -> dict[str, object]:
    engine = crear_engine(_database_url())
    try:
        await crear_esquema(engine)
        fabrica = crear_sessionmaker(engine)
        async with fabrica() as session:
            ya_existe = await session.get(OrganizacionModel, ORG_ID)
            if ya_existe is not None:
                return await _resumen(session, ya_existe.id)

            organizacion = Organizacion(id=ORG_ID, nombre="Fundación Semilla Digital")
            usuario = Usuario(
                id=USUARIO_ID,
                organizacion_id=ORG_ID,
                nombre="Tesorera Demo",
                email="tesorera@semilla.example",
                rol=Rol.TESORERO,
            )
            donante_1 = Donante(
                id=DONANTE_1_ID,
                organizacion_id=ORG_ID,
                nit=NIT.desde("900.123.456-6"),
                razon_social="Fundación Aliada Uno",
                tipo_donante="Empresa",
                creado_por=USUARIO_ID,
            )
            donante_2 = Donante(
                id=DONANTE_2_ID,
                organizacion_id=ORG_ID,
                nit=NIT.desde("800.197.268-9"),
                razon_social="Cooperación Internacional Dos",
                tipo_donante="Cooperación",
                creado_por=USUARIO_ID,
            )

            hoy = date.today()
            vigente = PeriodoVigencia(
                inicio=date(hoy.year, 1, 1), fin=date(hoy.year, 12, 31)
            )
            vencido = PeriodoVigencia(
                inicio=date(hoy.year - 2, 1, 1),
                fin=date(hoy.year - 2, 12, 31),
            )

            convenio_1 = Convenio(
                id=CONVENIO_1_ID,
                organizacion_id=ORG_ID,
                donante_id=DONANTE_1_ID,
                nombre="Convenio Semilla 2026",
                monto=Dinero.desde("100000000.00"),
                vigencia=vigente,
                creado_por=USUARIO_ID,
                porcentaje_administrativo=Decimal("0.1000"),
                rubros=[
                    Rubro(
                        id=RUBRO_MAT_1_ID,
                        convenio_id=CONVENIO_1_ID,
                        codigo="MAT",
                        nombre="Materiales",
                        tope=Dinero.desde("60000000.00"),
                    ),
                    Rubro(
                        id=RUBRO_TRA_1_ID,
                        convenio_id=CONVENIO_1_ID,
                        codigo="TRA",
                        nombre="Transporte",
                        tope=Dinero.desde("40000000.00"),
                    ),
                ],
            )
            convenio_2 = Convenio(
                id=CONVENIO_2_ID,
                organizacion_id=ORG_ID,
                donante_id=DONANTE_2_ID,
                nombre="Convenio Cooperación Vencido",
                monto=Dinero.desde("50000000.00"),
                vigencia=vencido,
                creado_por=USUARIO_ID,
                porcentaje_administrativo=Decimal("0.1000"),
                rubros=[
                    Rubro(
                        id=RUBRO_MAT_2_ID,
                        convenio_id=CONVENIO_2_ID,
                        codigo="MAT",
                        nombre="Materiales",
                        tope=Dinero.desde("25000000.00"),
                    ),
                    Rubro(
                        id=RUBRO_CAP_2_ID,
                        convenio_id=CONVENIO_2_ID,
                        codigo="CAP",
                        nombre="Capacitación",
                        tope=Dinero.desde("25000000.00"),
                    ),
                ],
            )

            org_repo = OrganizacionSqlAlchemyRepository(session)
            usuario_repo = UsuarioSqlAlchemyRepository(session)
            donante_repo = DonanteSqlAlchemyRepository(session)
            convenio_repo = ConvenioSqlAlchemyRepository(session)
            gasto_repo = GastoSqlAlchemyRepository(session)
            auditoria_repo = AuditoriaSqlAlchemyRepository(session)

            await org_repo.guardar(organizacion)
            await usuario_repo.guardar(usuario)
            await donante_repo.guardar(donante_1)
            await donante_repo.guardar(donante_2)
            await convenio_repo.guardar(convenio_1)
            await convenio_repo.guardar(convenio_2)

            fecha_soporte = hoy - timedelta(days=30)
            if not vigente.contiene(fecha_soporte):
                fecha_soporte = vigente.inicio
            contenido = b"%PDF-1.4 soporte de demostracion FinancIA"
            soporte = DocumentoSoporte(
                nombre_archivo="factura-demo.pdf",
                content_type="application/pdf",
                tamano_bytes=len(contenido),
                hash_sha256=hashlib.sha256(contenido).hexdigest(),
                contenido=contenido,
            )
            gasto = Gasto(
                id=GASTO_ID,
                organizacion_id=ORG_ID,
                convenio_id=CONVENIO_1_ID,
                valor=Dinero.desde("1500000.00"),
                fecha_soporte=fecha_soporte,
                proveedor=Proveedor(
                    nombre="Proveedor Demo S.A.S.",
                    nit=NIT.desde("830.114.539-5"),
                ),
                creado_por=USUARIO_ID,
                es_administrativo=False,
            )
            rubro_mat_1 = convenio_1.obtener_rubro("MAT")
            gasto.asignar_imputacion(
                Imputacion(convenio_id=CONVENIO_1_ID, rubro_codigo="MAT"),
                rubro_id=rubro_mat_1.id,
            )
            gasto.adjuntar_soporte(soporte)
            evento = gasto.confirmar(USUARIO_ID)
            convenio_1.registrar_ejecucion(
                rubro_mat_1, gasto.valor, fecha_soporte
            )
            await convenio_repo.guardar(convenio_1)
            await gasto_repo.guardar(gasto)
            await auditoria_repo.anexar(
                RegistroAuditoria(
                    id=uuid4(),
                    organizacion_id=ORG_ID,
                    usuario_id=USUARIO_ID,
                    actor_tipo=ActorTipo.HUMANO,
                    accion="confirmar_gasto",
                    entidad="Gasto",
                    entidad_id=gasto.id,
                    cambios={
                        "estado": EstadoGasto.CONFIRMADO.value,
                        "valor": str(gasto.valor),
                        "evento": repr(evento.event_id),
                    },
                    request_id="seed-c4",
                    trace_id="seed-c4",
                    ocurrido_at=ahora_utc(),
                )
            )
            await session.commit()
            return await _resumen(session, ORG_ID)
    finally:
        await cerrar_engine(engine)


async def _resumen(session, organizacion_id: UUID) -> dict[str, object]:
    from financia.contexts.ejecucion_gastos.infrastructure.models import (
        GastoModel,
    )
    from financia.contexts.gestion_fondos.infrastructure.models import (
        ConvenioModel,
        DonanteModel,
        RubroModel,
    )

    donantes = (
        await session.execute(
            select(DonanteModel).where(
                DonanteModel.organizacion_id == organizacion_id
            )
        )
    ).scalars()
    convenios = (
        await session.execute(
            select(ConvenioModel).where(
                ConvenioModel.organizacion_id == organizacion_id
            )
        )
    ).scalars()
    rubros = (
        await session.execute(
            select(RubroModel).where(
                RubroModel.organizacion_id == organizacion_id
            )
        )
    ).scalars()
    gastos = (
        await session.execute(
            select(GastoModel).where(
                GastoModel.organizacion_id == organizacion_id
            )
        )
    ).scalars()
    resumen = {
        "organizacion_id": str(organizacion_id),
        "donantes": len(list(donantes)),
        "convenios": len(list(convenios)),
        "rubros": len(list(rubros)),
        "gastos": len(list(gastos)),
    }
    return resumen


def main() -> int:
    resumen = asyncio.run(sembrar())
    print("Seed C4 aplicado:")
    for clave, valor in resumen.items():
        print(f"  {clave}: {valor}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
