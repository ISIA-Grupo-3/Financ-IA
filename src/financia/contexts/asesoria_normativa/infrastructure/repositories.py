"""Adaptadores SQLAlchemy de AsesoriaNormativa."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.asesoria_normativa.domain.cita import Cita
from financia.contexts.asesoria_normativa.domain.consulta_normativa import (
    ConsultaNormativa,
)
from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DIMENSIONES_EMBEDDING,
    DocumentoFuente,
    Fragmento,
)
from financia.contexts.asesoria_normativa.domain.estado_respuesta import (
    EstadoRespuesta,
)
from financia.contexts.asesoria_normativa.infrastructure.models import (
    CitaModel,
    ConsultaNormativaModel,
    DocumentoFuenteModel,
    FragmentoModel,
)


class DocumentoFuenteSqlAlchemyRepository:
    """Versiona documentos y fragmentos; cada versión es inmutable."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, documento: DocumentoFuente) -> None:
        existente = await self._session.get(DocumentoFuenteModel, documento.id)
        if existente is not None:
            return
        self._session.add(
            DocumentoFuenteModel(
                id=documento.id,
                titulo=documento.titulo,
                tipo_fuente=documento.tipo_fuente,
                version=documento.version,
                vigente_desde=documento.vigente_desde,
                hash_sha256=documento.hash_sha256,
                created_at=documento.created_at,
            )
        )
        await self._session.flush()
        for fragmento in documento.fragmentos:
            # Si el proveedor de embeddings falló, el Fragmento queda con un
            # vector nulo explícito y la recuperación usa el fallback léxico.
            vector = (
                list(fragmento.embedding)
                if fragmento.embedding
                else [0.0] * DIMENSIONES_EMBEDDING
            )
            self._session.add(
                FragmentoModel(
                    id=fragmento.id,
                    documento_fuente_id=documento.id,
                    articulo=fragmento.articulo,
                    seccion=fragmento.seccion,
                    contenido=fragmento.contenido,
                    embedding=vector,
                    orden=fragmento.orden,
                )
            )
        await self._session.flush()

    async def obtener(
        self, documento_id: UUID, *, version: int | None = None
    ) -> DocumentoFuente | None:
        consulta = select(DocumentoFuenteModel).where(
            DocumentoFuenteModel.id == documento_id
        )
        if version is not None:
            consulta = consulta.where(DocumentoFuenteModel.version == version)
        modelo = (
            await self._session.execute(consulta)
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return await self._a_dominio(modelo)

    async def obtener_por_titulo_version(
        self, titulo: str, version: int
    ) -> DocumentoFuente | None:
        modelo = (
            await self._session.execute(
                select(DocumentoFuenteModel).where(
                    DocumentoFuenteModel.titulo == titulo,
                    DocumentoFuenteModel.version == version,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        return await self._a_dominio(modelo)

    async def listar(self) -> list[DocumentoFuente]:
        modelos = (
            await self._session.execute(
                select(DocumentoFuenteModel).order_by(
                    DocumentoFuenteModel.titulo, DocumentoFuenteModel.version
                )
            )
        ).scalars()
        return [await self._a_dominio(modelo) for modelo in modelos]

    async def _a_dominio(self, modelo: DocumentoFuenteModel) -> DocumentoFuente:
        fragmentos = list(
            (
                await self._session.execute(
                    select(FragmentoModel)
                    .where(FragmentoModel.documento_fuente_id == modelo.id)
                    .order_by(FragmentoModel.orden)
                )
            ).scalars()
        )
        return DocumentoFuente(
            id=modelo.id,
            titulo=modelo.titulo,
            tipo_fuente=modelo.tipo_fuente,
            version=modelo.version,
            vigente_desde=modelo.vigente_desde,
            hash_sha256=modelo.hash_sha256,
            fragmentos=tuple(
                Fragmento(
                    id=fragmento.id,
                    documento_fuente_id=fragmento.documento_fuente_id,
                    orden=fragmento.orden,
                    contenido=fragmento.contenido,
                    embedding=tuple(fragmento.embedding),
                    articulo=fragmento.articulo,
                    seccion=fragmento.seccion,
                )
                for fragmento in fragmentos
            ),
            created_at=modelo.created_at,
        )


class ConsultaNormativaSqlAlchemyRepository:
    """Persiste consultas terminales y sus citas verificables."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def guardar(self, consulta: ConsultaNormativa) -> None:
        existente = await self._session.get(ConsultaNormativaModel, consulta.id)
        if existente is not None:
            return
        self._session.add(
            ConsultaNormativaModel(
                id=consulta.id,
                organizacion_id=consulta.organizacion_id,
                usuario_id=consulta.usuario_id,
                pregunta=consulta.pregunta,
                respuesta=consulta.respuesta,
                estado_respuesta=consulta.estado_respuesta.value,
                umbral_relevancia=consulta.umbral_relevancia,
                mejor_puntaje=consulta.mejor_puntaje,
                modelo=consulta.modelo,
                created_at=consulta.created_at,
            )
        )
        await self._session.flush()
        for cita in consulta.citas:
            self._session.add(
                CitaModel(
                    id=cita.id,
                    organizacion_id=consulta.organizacion_id,
                    consulta_id=consulta.id,
                    fragmento_id=cita.fragmento_id,
                    documento_fuente_id=cita.documento_fuente_id,
                    version_documento=cita.version_documento,
                    articulo=cita.articulo,
                    seccion=cita.seccion,
                    fragmento_texto=cita.fragmento_texto,
                    puntaje=cita.puntaje,
                )
            )
        await self._session.flush()

    async def obtener(
        self, organizacion_id: UUID, consulta_id: UUID
    ) -> ConsultaNormativa | None:
        modelo = (
            await self._session.execute(
                select(ConsultaNormativaModel).where(
                    ConsultaNormativaModel.id == consulta_id,
                    ConsultaNormativaModel.organizacion_id == organizacion_id,
                )
            )
        ).scalar_one_or_none()
        if modelo is None:
            return None
        filas_citas = (
            await self._session.execute(
                select(CitaModel, DocumentoFuenteModel.titulo)
                .join(
                    DocumentoFuenteModel,
                    DocumentoFuenteModel.id == CitaModel.documento_fuente_id,
                )
                .where(CitaModel.consulta_id == consulta_id)
                .order_by(CitaModel.puntaje.desc())
            )
        ).all()
        return ConsultaNormativa(
            id=modelo.id,
            organizacion_id=modelo.organizacion_id,
            usuario_id=modelo.usuario_id,
            pregunta=modelo.pregunta,
            respuesta=modelo.respuesta,
            estado_respuesta=EstadoRespuesta(modelo.estado_respuesta),
            umbral_relevancia=modelo.umbral_relevancia,
            mejor_puntaje=modelo.mejor_puntaje,
            modelo=modelo.modelo,
            citas=tuple(
                Cita(
                    id=cita.id,
                    documento_fuente_id=cita.documento_fuente_id,
                    fragmento_id=cita.fragmento_id,
                    version_documento=cita.version_documento,
                    fragmento_texto=cita.fragmento_texto,
                    puntaje=cita.puntaje,
                    articulo=cita.articulo,
                    seccion=cita.seccion,
                    titulo_documento=titulo,
                )
                for cita, titulo in filas_citas
            ),
            created_at=modelo.created_at,
        )
