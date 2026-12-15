"""Adaptadores SQLAlchemy de los puertos de GestionFondos.

`ConvenioRepository.guardar` implementa el bloqueo optimista de AD-06:
`UPDATE ... WHERE id = :id AND organizacion_id = :org AND version = :version`.
Si la actualización afecta 0 filas, lanza `CONFLICTO_CONCURRENCIA`.
"""

from __future__ import annotations

from typing import Any, cast
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.dinero import Dinero
from financia.contexts.gestion_fondos.domain.donante import Donante
from financia.contexts.gestion_fondos.domain.nit import NIT
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.contexts.gestion_fondos.infrastructure.models import (
    ConvenioModel,
    DonanteModel,
    RubroModel,
)
from financia.shared.domain.errors import (
    ConflictoConcurrenciaError,
    NoEncontradoError,
    RecursoDuplicadoError,
)


class DonanteSqlAlchemyRepository:
    """Repositorio de Donante con filtro obligatorio por organización."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, donante: Donante) -> None:
        existente = await self.obtener_por_nit(donante.organizacion_id, donante.nit)
        if existente is not None and existente.id != donante.id:
            raise RecursoDuplicadoError(
                "INV-DON-01: el NIT ya existe en la organización"
            )
        modelo = await self._session.get(DonanteModel, donante.id)
        if modelo is None:
            self._session.add(
                DonanteModel(
                    id=donante.id,
                    organizacion_id=donante.organizacion_id,
                    nit=donante.nit.valor,
                    razon_social=donante.razon_social,
                    tipo_donante=donante.tipo_donante,
                    created_at=donante.creado_at,
                    created_by=donante.creado_por,
                )
            )
        else:
            modelo.nit = donante.nit.valor
            modelo.razon_social = donante.razon_social
            modelo.tipo_donante = donante.tipo_donante
        try:
            await self._session.flush()
        except IntegrityError as exc:
            raise RecursoDuplicadoError(
                "INV-DON-01: el NIT ya existe en la organización"
            ) from exc

    async def obtener(
        self, organizacion_id: UUID, donante_id: UUID
    ) -> Donante | None:
        modelo = (
            await self._session.execute(
                select(DonanteModel).where(
                    DonanteModel.id == donante_id,
                    DonanteModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        return self._a_dominio(modelo) if modelo else None

    async def obtener_por_nit(
        self, organizacion_id: UUID, nit: NIT
    ) -> Donante | None:
        modelo = (
            await self._session.execute(
                select(DonanteModel).where(
                    DonanteModel.organizacion_id == organizacion_id,
                    DonanteModel.nit == nit.valor,
                )
            )
        ).scalar_one_or_none()
        return self._a_dominio(modelo) if modelo else None

    async def listar(self, organizacion_id: UUID) -> list[Donante]:
        modelos = (
            await self._session.execute(
                select(DonanteModel)
                .where(DonanteModel.organizacion_id == organizacion_id)
                .order_by(DonanteModel.razon_social)
            )
        ).scalars()
        return [self._a_dominio(modelo) for modelo in modelos]

    @staticmethod
    def _a_dominio(modelo: DonanteModel) -> Donante:
        return Donante(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            nit=NIT(modelo.nit),
            razon_social=modelo.razon_social,
            tipo_donante=modelo.tipo_donante,
            creado_por=modelo.created_by,
            creado_at=modelo.created_at,
        )


class ConvenioSqlAlchemyRepository:
    """Repositorio de Convenio con Rubros y bloqueo optimista por versión."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> Convenio | None:
        modelo = (
            await self._session.execute(
                select(ConvenioModel)
                .where(
                    ConvenioModel.id == convenio_id,
                    ConvenioModel.organizacion_id == organizacion_id,
                )
                .execution_options(populate_existing=True)
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        rubros = await self._rubros_de(modelo.id)
        return self._a_dominio(modelo, rubros)

    async def listar(self, organizacion_id: UUID) -> list[Convenio]:
        modelos = (
            await self._session.execute(
                select(ConvenioModel)
                .where(ConvenioModel.organizacion_id == organizacion_id)
                .order_by(ConvenioModel.nombre)
            )
        ).scalars()
        resultado: list[Convenio] = []
        for modelo in modelos:
            rubros = await self._rubros_de(modelo.id)
            resultado.append(self._a_dominio(modelo, rubros))
        return resultado

    async def guardar(self, convenio: Convenio) -> None:
        modelo = await self._session.get(ConvenioModel, convenio.id)
        if modelo is None:
            self._session.add(self._modelo_nuevo(convenio))
            await self._session.flush()
            for rubro in convenio.rubros:
                self._session.add(
                    self._rubro_modelo(rubro, convenio.organizacion_id)
                )
            try:
                await self._session.flush()
            except IntegrityError as exc:
                raise RecursoDuplicadoError(
                    "El código de Rubro ya existe en el Convenio"
                ) from exc
            return

        version_esperada = convenio.version
        resultado = await self._session.execute(
            update(ConvenioModel)
            .where(
                ConvenioModel.id == convenio.id,
                ConvenioModel.organizacion_id == convenio.organizacion_id,
                ConvenioModel.version == version_esperada,
            )
            .values(
                donante_id=convenio.donante_id,
                nombre=convenio.nombre,
                monto=convenio.monto.como_decimal(),
                vigencia_inicio=convenio.vigencia.inicio,
                vigencia_fin=convenio.vigencia.fin,
                porcentaje_administrativo=convenio.porcentaje_administrativo,
                ejecutado_administrativo=(
                    convenio.ejecutado_administrativo.como_decimal()
                ),
                version=version_esperada + 1,
            )
            .execution_options(synchronize_session=False)
        )
        if cast(CursorResult[Any], resultado).rowcount != 1:
            raise ConflictoConcurrenciaError(
                "El Convenio fue modificado por otra transacción; "
                "reintente la confirmación"
            )

        for rubro in convenio.rubros:
            actualizado = await self._session.execute(
                update(RubroModel)
                .where(
                    RubroModel.id == rubro.id,
                    RubroModel.convenio_id == convenio.id,
                    RubroModel.organizacion_id == convenio.organizacion_id,
                )
                .values(
                    codigo=rubro.codigo,
                    nombre=rubro.nombre,
                    tope=rubro.tope.como_decimal(),
                    ejecutado=rubro.ejecutado.como_decimal(),
                )
                .execution_options(synchronize_session=False)
            )
            if cast(CursorResult[Any], actualizado).rowcount != 1:
                raise NoEncontradoError(
                    f"No existe el Rubro {rubro.codigo} del Convenio"
                )
        convenio.version = version_esperada + 1

    async def _rubros_de(self, convenio_id: UUID) -> list[RubroModel]:
        return list(
            (
                await self._session.execute(
                    select(RubroModel)
                    .where(RubroModel.convenio_id == convenio_id)
                    .order_by(RubroModel.codigo)
                    .execution_options(populate_existing=True)
                )
            ).scalars()
        )

    @staticmethod
    def _modelo_nuevo(convenio: Convenio) -> ConvenioModel:
        return ConvenioModel(
            id=convenio.id,
            organizacion_id=convenio.organizacion_id,
            donante_id=convenio.donante_id,
            nombre=convenio.nombre,
            monto=convenio.monto.como_decimal(),
            vigencia_inicio=convenio.vigencia.inicio,
            vigencia_fin=convenio.vigencia.fin,
            porcentaje_administrativo=convenio.porcentaje_administrativo,
            ejecutado_administrativo=(
                convenio.ejecutado_administrativo.como_decimal()
            ),
            version=convenio.version,
            created_by=convenio.creado_por,
        )

    @staticmethod
    def _rubro_modelo(rubro: Rubro, organizacion_id: UUID) -> RubroModel:
        return RubroModel(
            id=rubro.id,
            organizacion_id=organizacion_id,
            convenio_id=rubro.convenio_id,
            codigo=rubro.codigo,
            nombre=rubro.nombre,
            tope=rubro.tope.como_decimal(),
            ejecutado=rubro.ejecutado.como_decimal(),
        )

    @staticmethod
    def _a_dominio(
        modelo: ConvenioModel, rubros: list[RubroModel]
    ) -> Convenio:
        return Convenio(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            donante_id=modelo.donante_id,
            nombre=modelo.nombre,
            monto=Dinero(modelo.monto),
            vigencia=PeriodoVigencia(
                inicio=modelo.vigencia_inicio, fin=modelo.vigencia_fin
            ),
            creado_por=modelo.created_by,
            porcentaje_administrativo=modelo.porcentaje_administrativo,
            ejecutado_administrativo=Dinero(modelo.ejecutado_administrativo),
            version=modelo.version,
            rubros=[
                Rubro(
                    id=rubro.id,
                    convenio_id=rubro.convenio_id,
                    codigo=rubro.codigo,
                    nombre=rubro.nombre,
                    tope=Dinero(rubro.tope),
                    ejecutado=Dinero(rubro.ejecutado),
                )
                for rubro in rubros
            ],
        )
