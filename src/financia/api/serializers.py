"""Traducción de agregados a los esquemas del contrato OpenAPI."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from financia.api.schemas.auditoria import RegistroAuditoriaOut
from financia.api.schemas.convenios import (
    ConvenioOut,
    RubroOut,
    SaldoRubroOut,
)
from financia.api.schemas.donantes import DonanteOut
from financia.api.schemas.gastos import (
    CampoExtraidoOut,
    EstadoGastoFiltro,
    GastoOut,
    PropuestaExtraccionOut,
    SoporteMetaOut,
)
from financia.api.schemas.informes import (
    InformeEjecucionOut,
    LineaInformeOut,
    SaldoInformeOut,
)
from financia.api.schemas.normativa import CitaOut, ConsultaNormativaOut
from financia.contexts.asesoria_normativa.domain.cita import Cita
from financia.contexts.asesoria_normativa.domain.consulta_normativa import (
    ConsultaNormativa,
)
from financia.contexts.asistencia_ia.domain.campo_extraido import (
    UMBRAL_REVISION,
)
from financia.contexts.asistencia_ia.infrastructure.models import (
    PropuestaCampoModel,
    PropuestaExtraccionModel,
)
from financia.contexts.ejecucion_gastos.domain.gasto import Gasto
from financia.contexts.ejecucion_gastos.domain.soporte import (
    CONTENT_TYPES_SOPORTE,
)
from financia.contexts.ejecucion_gastos.infrastructure.models import SoporteModel
from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.donante import Donante
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.contexts.gestion_fondos.infrastructure.models import ConvenioModel
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    RegistroAuditoria,
)
from financia.shared.domain.errors import SolicitudInvalidaError
from financia.shared.domain.ids import ahora_utc


def donante_out(donante: Donante) -> DonanteOut:
    return DonanteOut(
        id=donante.id,
        organizacionId=donante.organizacion_id,
        nit=donante.nit.valor,
        razonSocial=donante.razon_social,
        tipoDonante=donante.tipo_donante,
        createdAt=donante.creado_at,
    )


def rubro_out(rubro: Rubro) -> RubroOut:
    return RubroOut(
        id=rubro.id,
        codigo=rubro.codigo,
        nombre=rubro.nombre,
        tope=str(rubro.tope),
        ejecutado=str(rubro.ejecutado),
        saldoDisponible=str(rubro.saldo_disponible),
    )


async def convenio_out(
    session: AsyncSession, convenio: Convenio
) -> ConvenioOut:
    creado = await session.scalar(
        select(ConvenioModel.created_at).where(ConvenioModel.id == convenio.id)
    )
    return ConvenioOut(
        id=convenio.id,
        organizacionId=convenio.organizacion_id,
        donanteId=convenio.donante_id,
        nombre=convenio.nombre,
        monto=str(convenio.monto),
        vigenciaInicio=convenio.vigencia.inicio,
        vigenciaFin=convenio.vigencia.fin,
        porcentajeAdministrativo=float(convenio.porcentaje_administrativo),
        ejecutadoAdministrativo=str(convenio.ejecutado_administrativo),
        limiteAdministrativo=str(convenio.limite_administrativo),
        rubros=[rubro_out(rubro) for rubro in convenio.rubros],
        version=convenio.version,
        createdAt=creado or ahora_utc(),
    )


def saldo_rubro_out(convenio: Convenio, rubro: Rubro) -> SaldoRubroOut:
    return SaldoRubroOut(
        convenioId=convenio.id,
        rubroId=rubro.id,
        codigo=rubro.codigo,
        nombre=rubro.nombre,
        tope=str(rubro.tope),
        ejecutado=str(rubro.ejecutado),
        saldoDisponible=str(rubro.saldo_disponible),
        ejecutadoAdministrativo=str(convenio.ejecutado_administrativo),
        limiteAdministrativo=str(convenio.limite_administrativo),
        vigenciaInicio=convenio.vigencia.inicio,
        vigenciaFin=convenio.vigencia.fin,
        version=convenio.version,
    )


async def _soporte_meta(
    session: AsyncSession, organizacion_id: UUID, gasto_id: UUID
) -> SoporteMetaOut:
    modelo = (
        await session.execute(
            select(SoporteModel).where(
                SoporteModel.gasto_id == gasto_id,
                SoporteModel.organizacion_id == organizacion_id,
            )
        )
    ).scalar_one_or_none()
    if modelo is None:
        raise SolicitudInvalidaError("El Gasto no tiene Soporte registrado.")
    if modelo.content_type not in CONTENT_TYPES_SOPORTE:
        raise SolicitudInvalidaError(
            "El Soporte registrado tiene un tipo inválido."
        )
    return SoporteMetaOut(
        id=modelo.id,
        nombreArchivo=modelo.nombre_archivo,
        contentType=modelo.content_type,
        tamanoBytes=modelo.tamano_bytes,
        hashSha256=modelo.hash_sha256,
        createdAt=modelo.created_at,
    )


async def _propuesta(
    session: AsyncSession, organizacion_id: UUID, propuesta_id: UUID | None
) -> PropuestaExtraccionOut | None:
    if propuesta_id is None:
        return None
    modelo = (
        await session.execute(
            select(PropuestaExtraccionModel).where(
                PropuestaExtraccionModel.id == propuesta_id,
                PropuestaExtraccionModel.organizacion_id == organizacion_id,
            )
        )
    ).scalar_one_or_none()
    if modelo is None:
        return None
    campos = (
        await session.execute(
            select(PropuestaCampoModel)
            .where(PropuestaCampoModel.propuesta_id == modelo.id)
            .order_by(PropuestaCampoModel.campo)
        )
    ).scalars()
    return PropuestaExtraccionOut(
        id=modelo.id,
        gastoId=modelo.gasto_id,
        modelo=modelo.modelo,
        versionPrompt=modelo.version_prompt,
        campos=[
            CampoExtraidoOut(
                campo=campo.campo,
                valor=campo.valor,
                confianza=float(campo.confianza),
                requiereRevision=campo.confianza < UMBRAL_REVISION,
            )
            for campo in campos
        ],
        convenioPropuestoId=modelo.convenio_propuesto_id,
        rubroPropuestoId=modelo.rubro_propuesto_id,
        saldoResultante=(
            f"{modelo.saldo_resultante:.2f}"
            if modelo.saldo_resultante is not None
            else None
        ),
        emitidaAt=modelo.emitida_at,
    )


def propuesta_extraccion_out(resultado) -> PropuestaExtraccionOut:  # type: ignore[no-untyped-def]
    """Traduce `ResultadoPropuesta` al esquema del contrato."""

    return PropuestaExtraccionOut(
        id=resultado.propuesta_id,
        gastoId=resultado.gasto_id,
        modelo=resultado.modelo,
        versionPrompt=resultado.version_prompt,
        campos=[
            CampoExtraidoOut(
                campo=campo.campo,
                valor=campo.valor,
                confianza=float(campo.confianza.valor),
                requiereRevision=campo.requiere_revision,
            )
            for campo in resultado.campos
        ],
        convenioPropuestoId=resultado.convenio_id,
        convenioNombre=resultado.convenio_nombre,
        rubroPropuestoId=resultado.rubro_id,
        rubroCodigo=resultado.rubro_codigo,
        rubroNombre=resultado.rubro_nombre,
        saldoResultante=(
            f"{resultado.saldo_resultante:.2f}"
            if resultado.saldo_resultante is not None
            else None
        ),
        desdeCache=resultado.desde_cache,
        emitidaAt=resultado.emitida_at,
    )


async def gasto_out(session: AsyncSession, gasto: Gasto) -> GastoOut:
    return GastoOut(
        id=gasto.id,
        organizacionId=gasto.organizacion_id,
        convenioId=gasto.convenio_id,
        rubroId=gasto.rubro_id,
        propuestaId=gasto.propuesta_id,
        valor=str(gasto.valor),
        fechaSoporte=gasto.fecha_soporte,
        proveedorNombre=gasto.proveedor.nombre,
        proveedorNit=gasto.proveedor.nit.valor,
        esAdministrativo=gasto.es_administrativo,
        estado=EstadoGastoFiltro(gasto.estado.value),
        motivoAnulacion=gasto.motivo_anulacion,
        confirmadoAt=gasto.confirmado_at,
        confirmadoPor=gasto.confirmado_por,
        anuladoAt=gasto.anulado_at,
        anuladoPor=gasto.anulado_por,
        createdAt=gasto.creado_at,
        soporte=await _soporte_meta(
            session, gasto.organizacion_id, gasto.id
        ),
        propuesta=await _propuesta(
            session, gasto.organizacion_id, gasto.propuesta_id
        ),
    )


def informe_out(
    informe, saldos  # type: ignore[no-untyped-def]
) -> InformeEjecucionOut:
    """Traduce el agregado inmutable y sus saldos a la respuesta del contrato."""

    return InformeEjecucionOut(
        id=informe.id,
        organizacionId=informe.organizacion_id,
        convenioId=informe.convenio_id,
        fechaCorte=informe.fecha_corte,
        total=str(informe.total),
        estado=informe.estado,
        hashPdf=informe.hash_pdf,
        emitidoAt=informe.emitido_at,
        lineas=[
            LineaInformeOut(
                id=linea.id,
                gastoId=linea.gasto_id,
                rubroId=linea.rubro_id,
                fechaSoporte=linea.fecha_soporte,
                valor=str(linea.valor),
                proveedorNombre=linea.proveedor_nombre,
                proveedorNit=linea.proveedor_nit.valor,
                soporteId=linea.soporte_id,
                soporteNombreArchivo=linea.soporte_nombre_archivo,
                soporteHashSha256=linea.soporte_hash_sha256,
            )
            for linea in informe.lineas
        ],
        saldos=[
            SaldoInformeOut(
                convenioId=informe.convenio_id,
                rubroId=saldo.rubro_id,
                codigo=saldo.codigo,
                nombre=saldo.nombre,
                tope=str(saldo.tope),
                ejecutadoHastaCorte=str(saldo.ejecutado_hasta_corte),
                saldoDisponible=str(saldo.saldo_disponible),
            )
            for saldo in saldos
        ],
        pdfUrl=f"/api/v1/informes/{informe.id}/pdf",
    )


def cita_out(cita: Cita) -> CitaOut:
    return CitaOut(
        id=cita.id,
        documentoFuenteId=cita.documento_fuente_id,
        tituloDocumento=cita.titulo_documento,
        versionDocumento=cita.version_documento,
        articulo=cita.articulo,
        seccion=cita.seccion,
        fragmentoTexto=cita.fragmento_texto,
        puntaje=float(cita.puntaje),
    )


def consulta_normativa_out(
    consulta: ConsultaNormativa,
) -> ConsultaNormativaOut:
    return ConsultaNormativaOut(
        id=consulta.id,
        organizacionId=consulta.organizacion_id,
        pregunta=consulta.pregunta,
        respuesta=consulta.respuesta,
        estadoRespuesta=consulta.estado_respuesta.value,
        umbralRelevancia=float(consulta.umbral_relevancia),
        mejorPuntaje=(
            float(consulta.mejor_puntaje)
            if consulta.mejor_puntaje is not None
            else None
        ),
        modelo=consulta.modelo,
        citas=[cita_out(cita) for cita in consulta.citas],
        createdAt=consulta.created_at,
    )


def registro_auditoria_out(
    registro: RegistroAuditoria,
) -> RegistroAuditoriaOut:
    return RegistroAuditoriaOut(
        id=registro.id,
        organizacionId=registro.organizacion_id,
        usuarioId=registro.usuario_id,
        actorTipo=registro.actor_tipo.value,
        accion=registro.accion,
        entidad=registro.entidad,
        entidadId=registro.entidad_id,
        cambios=dict(registro.cambios),
        requestId=registro.request_id,
        traceId=registro.trace_id,
        ocurridoAt=registro.ocurrido_at,
    )
