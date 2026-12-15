"""Raíz de composición de la API: une contextos sin romper sus fronteras.

Este módulo es el único lugar donde la capa HTTP conoce a la vez el dominio de
GestionFondos y los puertos de EjecucionGastos. Los contextos siguen sin
importar ``domain`` ni ``application`` de otro contexto (E2-03).
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any, cast
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.asesoria_normativa.application.ports import (
    EmbeddingProvider,
    LLMProvider,
)
from financia.contexts.asesoria_normativa.infrastructure.embeddings import (
    GeminiEmbeddingAdapter,
    SimulatedEmbeddingAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.generacion import (
    GeminiLLMAdapter,
    SimulatedLLMAdapter,
)
from financia.contexts.asesoria_normativa.infrastructure.rag_repository import (
    RagSqlAlchemyRepository,
)
from financia.contexts.asesoria_normativa.infrastructure.repositories import (
    ConsultaNormativaSqlAlchemyRepository,
)
from financia.contexts.asistencia_ia.application.llm_contracts import (
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.application.ports import (
    ConvenioPropuesta,
    GastoParaPropuesta,
    RubroPropuesta,
    SaldoRubro,
)
from financia.contexts.asistencia_ia.application.ports import (
    LLMProvider as LLMProviderExtraccion,
)
from financia.contexts.asistencia_ia.infrastructure.extraction_cache import (
    ExtractionCache,
)
from financia.contexts.asistencia_ia.infrastructure.gemini_provider import (
    GeminiAdapter,
)
from financia.contexts.asistencia_ia.infrastructure.llm_log import LLMCallLogger
from financia.contexts.asistencia_ia.infrastructure.models import (
    PropuestaCampoModel,
    PropuestaExtraccionModel,
)
from financia.contexts.asistencia_ia.infrastructure.prompt_loader import (
    PromptLoader,
)
from financia.contexts.asistencia_ia.infrastructure.repositories import (
    PropuestaSqlAlchemyRepository,
)
from financia.contexts.asistencia_ia.infrastructure.resilient_provider import (
    ResilientProvider,
)
from financia.contexts.asistencia_ia.infrastructure.simulated_provider import (
    SimulatedAdapter,
)
from financia.contexts.ejecucion_gastos.application.ports import (
    ConvenioEjecucion,
    ConvenioReferencia,
    RubroEjecucion,
)
from financia.contexts.ejecucion_gastos.domain.dinero import Dinero
from financia.contexts.ejecucion_gastos.infrastructure.models import (
    GastoModel,
    SoporteModel,
)
from financia.contexts.ejecucion_gastos.infrastructure.repositories import (
    GastoSqlAlchemyRepository,
)
from financia.contexts.ejecucion_gastos.infrastructure.rubro_resolver import (
    RubroResolverSqlAlchemy,
)
from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.infrastructure.models import (
    ConvenioModel,
    DonanteModel,
    RubroModel,
)
from financia.contexts.gestion_fondos.infrastructure.repositories import (
    ConvenioSqlAlchemyRepository,
    DonanteSqlAlchemyRepository,
)
from financia.contexts.identidad_auditoria.infrastructure.models import (
    OrganizacionModel,
)
from financia.contexts.identidad_auditoria.infrastructure.repositories import (
    AuditoriaSqlAlchemyRepository,
)
from financia.contexts.rendicion_cuentas.application.ports import (
    DatosInforme,
    LineaFuente,
    SaldoFuente,
)
from financia.contexts.rendicion_cuentas.domain.dinero import (
    Dinero as DineroInforme,
)
from financia.contexts.rendicion_cuentas.infrastructure.pdf import (
    ReportLabPdfInforme,
)
from financia.contexts.rendicion_cuentas.infrastructure.repositories import (
    InformeSqlAlchemyRepository,
)
from financia.shared.domain.errors import (
    ConflictoConcurrenciaError,
    NoEncontradoError,
)
from financia.shared.domain.nit import NIT
from financia.shared.infrastructure.config import Settings

_REINTENTOS_CONCURRENCIA = 4


class ConvenioResolverAdapter:
    """Implementa ``ConvenioResolver`` leyendo el tenant en la misma sesión."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioReferencia | None:
        modelo = (
            await self._session.execute(
                select(ConvenioModel).where(
                    ConvenioModel.id == convenio_id,
                    ConvenioModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return ConvenioReferencia(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            nombre=modelo.nombre,
        )


class ConvenioEjecucionAdapter:
    """Implementa ``ConvenioEjecucionPort`` sobre el agregado Convenio."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._convenios = ConvenioSqlAlchemyRepository(session)

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioEjecucion | None:
        convenio = await self._convenios.obtener(organizacion_id, convenio_id)
        return _snapshot(convenio) if convenio is not None else None

    async def registrar_ejecucion(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID,
        valor: Dinero,
        fecha_soporte: date,
        es_administrativo: bool,
    ) -> ConvenioEjecucion:
        return await self._aplicar(
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            rubro_id=rubro_id,
            accion=lambda convenio, rubro: convenio.registrar_ejecucion(
                rubro,
                valor,
                fecha_soporte,
                es_administrativo=es_administrativo,
            ),
        )

    async def liberar_ejecucion(
        self,
        *,
        organizacion_id: UUID,
        convenio_id: UUID,
        rubro_id: UUID,
        valor: Dinero,
        es_administrativo: bool,
    ) -> ConvenioEjecucion:
        return await self._aplicar(
            organizacion_id=organizacion_id,
            convenio_id=convenio_id,
            rubro_id=rubro_id,
            accion=lambda convenio, rubro: convenio.liberar_ejecucion(
                rubro, valor, es_administrativo=es_administrativo
            ),
        )

    async def _aplicar(self, *, organizacion_id, convenio_id, rubro_id, accion):
        for intento in range(_REINTENTOS_CONCURRENCIA):
            convenio = await self._convenios.obtener(
                organizacion_id, convenio_id
            )
            if convenio is None:
                raise NoEncontradoError(
                    "No existe el Convenio en la organización."
                )
            rubro = next(
                (item for item in convenio.rubros if item.id == rubro_id),
                None,
            )
            if rubro is None:
                raise NoEncontradoError(
                    "No existe el Rubro en el Convenio indicado."
                )
            accion(convenio, rubro)
            try:
                await self._convenios.guardar(convenio)
            except ConflictoConcurrenciaError:
                if intento == _REINTENTOS_CONCURRENCIA - 1:
                    raise
                await asyncio.sleep(0.01 * (2**intento))
                continue
            return _snapshot(convenio)
        raise ConflictoConcurrenciaError(
            "No fue posible actualizar el Convenio; reintente."
        )


class AsistenciaGastoAdapter:
    """Implementa `GastoPropuestaPort` sin exponer el dominio de Gastos."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._gastos = GastoSqlAlchemyRepository(
            session, RubroResolverSqlAlchemy(session)
        )

    async def obtener(
        self, organizacion_id: UUID, gasto_id: UUID
    ) -> GastoParaPropuesta | None:
        gasto = await self._gastos.obtener(organizacion_id, gasto_id)
        if gasto is None:
            return None
        soporte = None
        if gasto.soporte is not None and gasto.soporte.contenido is not None:
            soporte = SolicitudExtraccion(
                contenido=gasto.soporte.contenido,
                content_type=gasto.soporte.content_type,
                nombre_archivo=gasto.soporte.nombre_archivo,
            )
        return GastoParaPropuesta(
            id=gasto.id,
            organizacion_id=gasto.organizacion_id,
            convenio_id=gasto.convenio_id,
            rubro_id=gasto.rubro_id,
            valor=gasto.valor,
            estado=gasto.estado.value,
            propuesta_id=gasto.propuesta_id,
            soporte=soporte,
        )

    async def vincular_propuesta(
        self,
        organizacion_id: UUID,
        gasto_id: UUID,
        propuesta_id: UUID,
    ) -> None:
        resultado = await self._session.execute(
            update(GastoModel)
            .where(
                GastoModel.id == gasto_id,
                GastoModel.organizacion_id == organizacion_id,
            )
            .values(propuesta_id=propuesta_id)
            .execution_options(synchronize_session=False)
        )
        if cast(CursorResult[Any], resultado).rowcount != 1:
            raise NoEncontradoError("No existe el Gasto solicitado.")


class AsistenciaConvenioAdapter:
    """Implementa `ConvenioPropuestaPort` sobre el agregado Convenio."""

    def __init__(self, session: AsyncSession) -> None:
        self._convenios = ConvenioSqlAlchemyRepository(session)

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioPropuesta | None:
        convenio = await self._convenios.obtener(
            organizacion_id, convenio_id
        )
        if convenio is None:
            return None
        return ConvenioPropuesta(
            id=convenio.id,
            nombre=convenio.nombre,
            rubros=tuple(
                RubroPropuesta(
                    id=rubro.id,
                    codigo=rubro.codigo,
                    nombre=rubro.nombre,
                    saldo_disponible=rubro.saldo_disponible,
                )
                for rubro in convenio.rubros
            ),
        )


class AsistenciaSaldoAdapter:
    """Implementa `SaldoRubroPort` para el flujo del agente (RF-05)."""

    def __init__(self, session: AsyncSession) -> None:
        self._convenios = ConvenioSqlAlchemyRepository(session)

    async def obtener(
        self, organizacion_id: UUID, convenio_id: UUID, rubro_id: UUID
    ) -> SaldoRubro | None:
        convenio = await self._convenios.obtener(
            organizacion_id, convenio_id
        )
        if convenio is None:
            return None
        rubro = next(
            (item for item in convenio.rubros if item.id == rubro_id), None
        )
        if rubro is None:
            return None
        return SaldoRubro(
            convenio_id=convenio.id,
            rubro_id=rubro.id,
            codigo=rubro.codigo,
            nombre=rubro.nombre,
            tope=rubro.tope,
            ejecutado=rubro.ejecutado,
            saldo_disponible=rubro.saldo_disponible,
            ejecutado_administrativo=convenio.ejecutado_administrativo,
            limite_administrativo=convenio.limite_administrativo,
            vigencia_inicio=convenio.vigencia.inicio,
            vigencia_fin=convenio.vigencia.fin,
            version=convenio.version,
        )


class FuenteInformeAdapter:
    """Adapta GestionFondos y EjecucionGastos a `FuenteInformePort` (RF-11).

    Solo lee hechos confirmados hasta la Fecha de corte. No usa
    `rubros.ejecutado` actual: recalcula la ejecución histórica con las líneas
    incluidas en el Informe (data-model.md §9.2).
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def obtener(
        self,
        organizacion_id: UUID,
        convenio_id: UUID,
        fecha_corte: date,
    ) -> DatosInforme | None:
        convenio = await self._convenio(organizacion_id, convenio_id)
        if convenio is None:
            return None
        organizacion = await self._session.get(
            OrganizacionModel, organizacion_id
        )
        donante = await self._donante(organizacion_id, convenio.donante_id)
        rubros = await self._rubros(organizacion_id, convenio_id)
        filas = (
            await self._session.execute(
                select(GastoModel, SoporteModel)
                .join(
                    SoporteModel,
                    SoporteModel.gasto_id == GastoModel.id,
                )
                .where(
                    GastoModel.organizacion_id == organizacion_id,
                    GastoModel.convenio_id == convenio_id,
                    GastoModel.estado == "Confirmado",
                    GastoModel.fecha_soporte <= fecha_corte,
                )
                .order_by(GastoModel.fecha_soporte, GastoModel.id)
            )
        ).all()
        lineas = tuple(
            LineaFuente(
                gasto_id=gasto.id,
                rubro_id=gasto.rubro_id,
                fecha_soporte=gasto.fecha_soporte,
                valor=DineroInforme(gasto.valor),
                proveedor_nombre=gasto.proveedor_nombre,
                proveedor_nit=NIT(gasto.proveedor_nit),
                soporte_id=soporte.id,
                soporte_nombre_archivo=soporte.nombre_archivo,
                soporte_hash_sha256=soporte.hash_sha256,
                es_administrativo=gasto.es_administrativo,
            )
            for gasto, soporte in filas
            if gasto.rubro_id is not None
        )
        ejecutado_administrativo = sum(
            (
                linea.valor
                for linea in lineas
                if linea.es_administrativo
            ),
            DineroInforme.cero(),
        )
        return DatosInforme(
            convenio_id=convenio_id,
            convenio_nombre=convenio.nombre,
            esal_nombre=(
                organizacion.nombre
                if organizacion is not None
                else "ESAL no registrada en el prototipo"
            ),
            donante_nombre=donante.razon_social,
            donante_nit=NIT(donante.nit),
            convenio_monto=DineroInforme(convenio.monto),
            porcentaje_administrativo=convenio.porcentaje_administrativo,
            ejecutado_administrativo=ejecutado_administrativo,
            lineas=lineas,
            saldos=_saldos_de_rubros(rubros, lineas),
        )

    async def saldos(
        self,
        organizacion_id: UUID,
        convenio_id: UUID,
        lineas: tuple,
    ) -> tuple[SaldoFuente, ...]:
        rubros = await self._rubros(organizacion_id, convenio_id)
        return _saldos_de_rubros(rubros, lineas)

    async def nombre_convenio(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> str:
        convenio = await self._convenio(organizacion_id, convenio_id)
        if convenio is None:
            raise NoEncontradoError(
                "No existe el Convenio solicitado en la organización."
            )
        return convenio.nombre

    async def _convenio(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> ConvenioModel | None:
        return (
            await self._session.execute(
                select(ConvenioModel).where(
                    ConvenioModel.id == convenio_id,
                    ConvenioModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()

    async def _donante(
        self, organizacion_id: UUID, donante_id: UUID
    ) -> DonanteModel:
        donante = (
            await self._session.execute(
                select(DonanteModel).where(
                    DonanteModel.id == donante_id,
                    DonanteModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if donante is None:
            raise NoEncontradoError(
                "No existe el Donante del Convenio en la organización."
            )
        return donante

    async def _rubros(
        self, organizacion_id: UUID, convenio_id: UUID
    ) -> list[RubroModel]:
        return list(
            (
                await self._session.execute(
                    select(RubroModel)
                    .where(
                        RubroModel.organizacion_id == organizacion_id,
                        RubroModel.convenio_id == convenio_id,
                    )
                    .order_by(RubroModel.codigo)
                )
            ).scalars()
        )


def _saldos_de_rubros(
    rubros: list[RubroModel], lineas: tuple
) -> tuple[SaldoFuente, ...]:
    ejecutado: dict[UUID, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for linea in lineas:
        ejecutado[linea.rubro_id] += linea.valor.como_decimal()
    saldos: list[SaldoFuente] = []
    for rubro in rubros:
        usado = ejecutado.get(rubro.id, Decimal("0.00"))
        tope = DineroInforme(rubro.tope)
        ejecutado_dinero = DineroInforme(usado)
        saldo = (
            tope.restar(ejecutado_dinero)
            if tope >= ejecutado_dinero
            else DineroInforme.cero()
        )
        saldos.append(
            SaldoFuente(
                rubro_id=rubro.id,
                codigo=rubro.codigo,
                nombre=rubro.nombre,
                tope=tope,
                ejecutado_hasta_corte=ejecutado_dinero,
                saldo_disponible=saldo,
            )
        )
    return tuple(saldos)


def crear_repositorio_donantes(session: AsyncSession) -> DonanteSqlAlchemyRepository:
    """Fábrica de repositorio de Donantes para la capa HTTP."""

    return DonanteSqlAlchemyRepository(session)


def crear_repositorio_convenios(
    session: AsyncSession,
) -> ConvenioSqlAlchemyRepository:
    """Fábrica de repositorio de Convenios para la capa HTTP."""

    return ConvenioSqlAlchemyRepository(session)


def crear_repositorio_gastos(session: AsyncSession) -> GastoSqlAlchemyRepository:
    """Fábrica de repositorio de Gastos con su resolución de Rubros."""

    return GastoSqlAlchemyRepository(
        session, RubroResolverSqlAlchemy(session)
    )


def crear_rubro_resolver(session: AsyncSession) -> RubroResolverSqlAlchemy:
    """Fábrica del resolutor de Rubros para los casos de uso de Gastos."""

    return RubroResolverSqlAlchemy(session)


def crear_repositorio_propuestas(
    session: AsyncSession,
) -> PropuestaSqlAlchemyRepository:
    """Fábrica de repositorio de Propuestas de extracción."""

    return PropuestaSqlAlchemyRepository(session)


def crear_repositorio_informes(
    session: AsyncSession,
) -> InformeSqlAlchemyRepository:
    """Fábrica de repositorio de Informes de ejecución."""

    return InformeSqlAlchemyRepository(session)


def crear_pdf_informe() -> ReportLabPdfInforme:
    """Fábrica del generador PDF determinista de Informes."""

    return ReportLabPdfInforme()


def crear_recuperador_normativo(
    session: AsyncSession,
) -> RagSqlAlchemyRepository:
    """Fábrica del recuperador RAG del corpus normativo."""

    return RagSqlAlchemyRepository(session)


def crear_repositorio_consultas(
    session: AsyncSession,
) -> ConsultaNormativaSqlAlchemyRepository:
    """Fábrica de repositorio de Consultas normativas."""

    return ConsultaNormativaSqlAlchemyRepository(session)


def crear_repositorio_auditoria(
    session: AsyncSession,
) -> AuditoriaSqlAlchemyRepository:
    """Fábrica de repositorio de solo anexado de Auditoría."""

    return AuditoriaSqlAlchemyRepository(session)


async def resumen_propuesta(
    session: AsyncSession, organizacion_id: UUID, propuesta_id: UUID
) -> dict:
    """Resumen auditable de una Propuesta, siempre filtrado por organización."""

    modelo = (
        await session.execute(
            select(PropuestaExtraccionModel).where(
                PropuestaExtraccionModel.id == propuesta_id,
                PropuestaExtraccionModel.organizacion_id == organizacion_id,
            )
        )
    ).scalar_one_or_none()
    if modelo is None:
        return {"propuestaId": str(propuesta_id)}
    campos = (
        await session.execute(
            select(PropuestaCampoModel)
            .where(PropuestaCampoModel.propuesta_id == propuesta_id)
            .order_by(PropuestaCampoModel.campo)
        )
    ).scalars()
    return {
        "propuestaId": str(modelo.id),
        "modelo": modelo.modelo,
        "versionPrompt": modelo.version_prompt,
        "campos": [
            {
                "campo": campo.campo,
                "valor": campo.valor,
                "confianza": float(campo.confianza),
            }
            for campo in campos
        ],
        "convenioPropuestoId": (
            str(modelo.convenio_propuesto_id)
            if modelo.convenio_propuesto_id
            else None
        ),
        "rubroPropuestoId": (
            str(modelo.rubro_propuesto_id)
            if modelo.rubro_propuesto_id
            else None
        ),
        "saldoResultante": (
            f"{modelo.saldo_resultante:.2f}"
            if modelo.saldo_resultante is not None
            else None
        ),
    }


def crear_llm_provider(settings: Settings) -> ResilientProvider:
    """Selecciona adaptador por `LLM_MODE` y envuelve la cadena NFR-06."""

    logger = LLMCallLogger(settings.llm_evidence_path)
    prompt_loader = PromptLoader()
    base: LLMProviderExtraccion
    if settings.llm_mode == "simulated":
        base = SimulatedAdapter(prompt_loader=prompt_loader)
    else:
        base = GeminiAdapter(
            api_key=(
                settings.gemini_api_key.get_secret_value()
                if settings.gemini_api_key is not None
                else None
            ),
            modelo=settings.gemini_model,
            timeout_segundos=settings.llm_timeout_seconds,
            prompt_loader=prompt_loader,
            logger=logger,
        )
    return ResilientProvider(
        proveedor=base,
        cache=ExtractionCache(settings.llm_cache_dir),
        logger=logger,
        timeout_segundos=settings.llm_timeout_seconds,
    )


def crear_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """Selecciona embeddings reales o el modo sin red que degrada a léxico."""

    if settings.embedding_mode == "simulated":
        return SimulatedEmbeddingAdapter(
            modelo=settings.embedding_model,
            dimensiones=settings.embedding_dimensions,
        )
    return GeminiEmbeddingAdapter(
        api_key=(
            settings.gemini_api_key.get_secret_value()
            if settings.gemini_api_key is not None
            else None
        ),
        modelo=settings.embedding_model,
        dimensiones=settings.embedding_dimensions,
        timeout_segundos=settings.llm_timeout_seconds,
    )


def crear_generador_normativo(settings: Settings) -> LLMProvider:
    """Selecciona Gemini o la respuesta extractiva determinista."""

    if settings.llm_mode == "simulated":
        return SimulatedLLMAdapter()
    return GeminiLLMAdapter(
        api_key=(
            settings.gemini_api_key.get_secret_value()
            if settings.gemini_api_key is not None
            else None
        ),
        modelo=settings.gemini_model,
        timeout_segundos=settings.llm_timeout_seconds,
    )


def _snapshot(convenio: Convenio) -> ConvenioEjecucion:
    return ConvenioEjecucion(
        id=convenio.id,
        organizacion_id=convenio.organizacion_id,
        monto=convenio.monto,
        vigencia_inicio=convenio.vigencia.inicio,
        vigencia_fin=convenio.vigencia.fin,
        porcentaje_administrativo=convenio.porcentaje_administrativo,
        ejecutado_administrativo=convenio.ejecutado_administrativo,
        version=convenio.version,
        rubros=tuple(
            RubroEjecucion(
                id=rubro.id,
                codigo=rubro.codigo,
                nombre=rubro.nombre,
                tope=rubro.tope,
                ejecutado=rubro.ejecutado,
            )
            for rubro in convenio.rubros
        ),
    )


def dinero_a_texto(valor: Dinero | Decimal | None) -> str | None:
    """Serializa dinero como string decimal de dos posiciones."""

    if valor is None:
        return None
    if isinstance(valor, Dinero):
        return str(valor)
    return f"{Decimal(valor):.2f}"
