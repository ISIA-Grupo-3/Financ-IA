"""Caso de uso `ResponderConsulta`: RAG con umbral estricto y citas (RF-08/09/10).

La IA solo redacta a partir de los Fragmentos recuperados. Si el embedding falla,
la recuperación degrada a léxica y el evento queda registrado en el log
estructurado. Si ningún Fragmento supera 0,75, la respuesta es `SinFundamento`,
sin citas y sin conclusión normativa (INV-NOR-01).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal
from time import perf_counter
from uuid import UUID

import structlog

from financia.contexts.asesoria_normativa.application.lexico import (
    puntaje_lexico,
    seleccionar_por_umbral,
)
from financia.contexts.asesoria_normativa.application.ports import (
    ConsultaNormativaRepository,
    EmbeddingProvider,
    FragmentoRecuperado,
    LLMProvider,
    RecuperadorFragmentos,
)
from financia.contexts.asesoria_normativa.application.rag_errors import (
    EmbeddingError,
)
from financia.contexts.asesoria_normativa.domain.cita import Cita
from financia.contexts.asesoria_normativa.domain.consulta_normativa import (
    ConsultaNormativa,
)
from financia.contexts.asesoria_normativa.domain.relevancia import (
    UMBRAL_RELEVANCIA,
)
from financia.shared.domain.ids import nuevo_id

logger = structlog.get_logger("financia.normativa.consulta")

MENSAJE_SIN_FUNDAMENTO = "Sin fundamento en el corpus normativo disponible."


@dataclass(frozen=True, slots=True)
class ResultadoConsulta:
    """Consulta emitida y latencias por etapa, sin contenido en los logs."""

    consulta: ConsultaNormativa
    latencia_recuperacion_ms: float
    latencia_generacion_ms: float
    degradado_lexico: bool
    motivo_degradacion: str | None


class ResponderConsulta:
    """Orquesta recuperación, umbral, generación anclada y persistencia."""

    def __init__(
        self,
        *,
        recuperador: RecuperadorFragmentos,
        consultas: ConsultaNormativaRepository,
        embeddings: EmbeddingProvider,
        llm: LLMProvider,
        limite: int = 5,
        max_citas: int = 3,
    ) -> None:
        if limite <= 0:
            raise ValueError("El límite de recuperación debe ser positivo")
        if max_citas <= 0:
            raise ValueError("El número máximo de citas debe ser positivo")
        self._recuperador = recuperador
        self._consultas = consultas
        self._embeddings = embeddings
        self._llm = llm
        self._limite = limite
        self._max_citas = max_citas

    async def ejecutar(
        self,
        *,
        organizacion_id: UUID,
        pregunta: str,
        usuario_id: UUID | None = None,
    ) -> ResultadoConsulta:
        inicio_recuperacion = perf_counter()
        candidatos, degradado, motivo = await self._recuperar(pregunta)
        latencia_recuperacion = _ms(inicio_recuperacion)

        mejor = max(
            (candidato.puntaje for candidato in candidatos), default=None
        )
        seleccionados = seleccionar_por_umbral(
            candidatos, UMBRAL_RELEVANCIA
        )[: self._max_citas]

        inicio_generacion = perf_counter()
        if seleccionados:
            respuesta = await self._generar(pregunta, seleccionados)
        else:
            respuesta = MENSAJE_SIN_FUNDAMENTO
        latencia_generacion = _ms(inicio_generacion)

        consulta = ConsultaNormativa.emitir(
            organizacion_id=organizacion_id,
            pregunta=pregunta,
            modelo=self._llm.modelo,
            mejor_puntaje=mejor,
            citas=tuple(self._cita(item) for item in seleccionados),
            respuesta=respuesta,
            usuario_id=usuario_id,
        )
        if not seleccionados:
            consulta = replace(consulta, respuesta=MENSAJE_SIN_FUNDAMENTO)

        await self._consultas.guardar(consulta)

        logger.info(
            "consulta_normativa",
            consulta_id=str(consulta.id),
            organizacion_id=str(organizacion_id),
            estado_respuesta=consulta.estado_respuesta.value,
            mejor_puntaje=(
                str(consulta.mejor_puntaje)
                if consulta.mejor_puntaje is not None
                else None
            ),
            citas=len(consulta.citas),
            latencia_recuperacion_ms=latencia_recuperacion,
            latencia_generacion_ms=latencia_generacion,
            degradado_lexico=degradado,
            motivo_degradacion=motivo,
            pregunta_len=len(pregunta),
        )
        return ResultadoConsulta(
            consulta=consulta,
            latencia_recuperacion_ms=latencia_recuperacion,
            latencia_generacion_ms=latencia_generacion,
            degradado_lexico=degradado,
            motivo_degradacion=motivo,
        )

    async def _recuperar(
        self, pregunta: str
    ) -> tuple[list[FragmentoRecuperado], bool, str | None]:
        try:
            vectores = await self._embeddings.embed([pregunta])
            if len(vectores) != 1:
                raise EmbeddingError(
                    "El proveedor devolvió una cantidad inesperada de "
                    "embeddings para la consulta."
                )
            candidatos = await self._recuperador.buscar_por_embedding(
                vectores[0], self._limite
            )
            if candidatos:
                return candidatos, False, None
            # El corpus se ingirió sin embeddings (degradación previa): el
            # filtro de vectores nulos deja la búsqueda vacía. Se usa léxico.
            base = await self._recuperador.listar()
            if base:
                motivo = (
                    "corpus_sin_embeddings: el corpus no tiene vectores "
                    "utilizables; se usa búsqueda léxica."
                )
                logger.warning(
                    "rag_degradado",
                    componente="corpus",
                    motivo=motivo,
                )
                return self._lexico(pregunta, base), True, motivo
            return [], False, None
        except EmbeddingError as exc:
            motivo = type(exc).__name__ + ": " + str(exc)
            logger.warning(
                "rag_degradado",
                componente="embedding",
                motivo=motivo,
            )
            base = await self._recuperador.listar()
            return self._lexico(pregunta, base), True, motivo

    def _lexico(
        self, pregunta: str, base: list[FragmentoRecuperado]
    ) -> list[FragmentoRecuperado]:
        puntuados = [
            replace(
                fragmento,
                puntaje=puntaje_lexico(pregunta, fragmento.contenido),
            )
            for fragmento in base
        ]
        return sorted(
            puntuados, key=lambda item: item.puntaje, reverse=True
        )[: self._limite]

    async def _generar(
        self, pregunta: str, fragmentos: list[FragmentoRecuperado]
    ) -> str:
        try:
            respuesta = await self._llm.generar(
                pregunta=pregunta, fragmentos=fragmentos
            )
            if not respuesta.strip():
                raise ValueError("El proveedor devolvió una respuesta vacía.")
            return respuesta.strip()
        except Exception as exc:  # noqa: BLE001 - degradación controlada
            logger.warning(
                "generacion_normativa_degradada",
                error_type=type(exc).__name__,
            )
            return _respuesta_extractiva(fragmentos[0])

    @staticmethod
    def _cita(fragmento: FragmentoRecuperado) -> Cita:
        puntaje = min(max(fragmento.puntaje, Decimal("0")), Decimal("1"))
        return Cita(
            id=nuevo_id(),
            documento_fuente_id=fragmento.documento_fuente_id,
            fragmento_id=fragmento.fragmento_id,
            version_documento=fragmento.version_documento,
            fragmento_texto=fragmento.contenido,
            puntaje=puntaje,
            articulo=fragmento.articulo,
            seccion=fragmento.seccion,
            titulo_documento=fragmento.documento_titulo,
        )


def _respuesta_extractiva(fragmento: FragmentoRecuperado) -> str:
    referencia = fragmento.articulo or fragmento.seccion or "el corpus"
    texto = fragmento.contenido.strip()
    if len(texto) > 1200:
        texto = texto[:1200].rstrip() + "…"
    return (
        f"De acuerdo con {fragmento.documento_titulo} ({referencia}, "
        f"versión {fragmento.version_documento}): {texto}"
    )


def _ms(inicio: float) -> float:
    return round((perf_counter() - inicio) * 1000, 2)
