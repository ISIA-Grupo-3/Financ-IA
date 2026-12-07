"""Integración de NIT único y bloqueo optimista (RF-01, NFR-11)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.dinero import Dinero
from financia.contexts.gestion_fondos.domain.donante import Donante
from financia.contexts.gestion_fondos.domain.nit import NIT
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.contexts.gestion_fondos.infrastructure.repositories import (
    ConvenioSqlAlchemyRepository,
    DonanteSqlAlchemyRepository,
)
from financia.shared.domain.errors import (
    ConflictoConcurrenciaError,
    RecursoDuplicadoError,
)


def _donante(organizacion_id, nit: str = "900.123.456-6") -> Donante:
    return Donante(
        id=uuid4(),
        organizacion_id=organizacion_id,
        nit=NIT.desde(nit),
        razon_social="Donante de integración",
        tipo_donante="Empresa",
        creado_por=uuid4(),
    )


def _convenio(organizacion_id, donante_id) -> Convenio:
    convenio_id = uuid4()
    return Convenio(
        id=convenio_id,
        organizacion_id=organizacion_id,
        donante_id=donante_id,
        nombre="Convenio de integración",
        monto=Dinero.desde("6000000.00"),
        vigencia=PeriodoVigencia(
            inicio=date(2026, 1, 1), fin=date(2026, 12, 31)
        ),
        creado_por=uuid4(),
        porcentaje_administrativo=Decimal("0.1000"),
        rubros=[
            Rubro(
                id=uuid4(),
                convenio_id=convenio_id,
                codigo="MAT",
                nombre="Materiales",
                tope=Dinero.desde("6000000.00"),
            )
        ],
    )


@pytest.mark.rf("RF-01")
async def test_rf01_nit_unico_por_organizacion(fabrica_sesiones) -> None:
    organizacion_id = uuid4()
    async with fabrica_sesiones() as session:
        repo = DonanteSqlAlchemyRepository(session)
        await repo.guardar(_donante(organizacion_id))
        await session.commit()

        with pytest.raises(RecursoDuplicadoError):
            await repo.guardar(_donante(organizacion_id))
        await session.rollback()


@pytest.mark.rf("RF-01")
async def test_rf01_mismo_nit_en_otra_organizacion_es_valido(
    fabrica_sesiones,
) -> None:
    async with fabrica_sesiones() as session:
        repo = DonanteSqlAlchemyRepository(session)
        await repo.guardar(_donante(uuid4()))
        await repo.guardar(_donante(uuid4()))
        await session.commit()


@pytest.mark.nfr("NFR-11")
@pytest.mark.rf("RF-06")
async def test_nfr11_conflicto_de_version_en_convenio(
    fabrica_sesiones,
) -> None:
    organizacion_id = uuid4()
    donante = _donante(organizacion_id)
    convenio = _convenio(organizacion_id, donante.id)

    async with fabrica_sesiones() as session:
        await DonanteSqlAlchemyRepository(session).guardar(donante)
        await ConvenioSqlAlchemyRepository(session).guardar(convenio)
        await session.commit()

    async with fabrica_sesiones() as sesion_a, fabrica_sesiones() as sesion_b:
        repo_a = ConvenioSqlAlchemyRepository(sesion_a)
        repo_b = ConvenioSqlAlchemyRepository(sesion_b)
        convenio_a = await repo_a.obtener(organizacion_id, convenio.id)
        convenio_b = await repo_b.obtener(organizacion_id, convenio.id)
        assert convenio_a is not None and convenio_b is not None
        assert convenio_a.version == 0 and convenio_b.version == 0

        convenio_a.registrar_ejecucion(
            "MAT", Dinero.desde("500000.00"), date(2026, 6, 1)
        )
        await repo_a.guardar(convenio_a)
        await sesion_a.commit()
        assert convenio_a.version == 1

        convenio_b.registrar_ejecucion(
            "MAT", Dinero.desde("500000.00"), date(2026, 6, 1)
        )
        with pytest.raises(ConflictoConcurrenciaError):
            await repo_b.guardar(convenio_b)
        await sesion_b.rollback()

    async with fabrica_sesiones() as session:
        final = await ConvenioSqlAlchemyRepository(session).obtener(
            organizacion_id, convenio.id
        )
        assert final is not None
        assert final.version == 1
        assert final.obtener_rubro("MAT").ejecutado == Dinero.desde(
            "500000.00"
        )
