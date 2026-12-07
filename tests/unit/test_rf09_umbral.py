"""Pruebas del umbral estricto de RAG y citas (RF-09, INV-NOR-01)."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from financia.contexts.asesoria_normativa.domain.cita import Cita
from financia.contexts.asesoria_normativa.domain.consulta_normativa import (
    ConsultaNormativa,
)
from financia.contexts.asesoria_normativa.domain.estado_respuesta import (
    EstadoRespuesta,
)


def _cita(puntaje: str = "0.90") -> Cita:
    return Cita(
        documento_fuente_id=uuid4(),
        fragmento_id=uuid4(),
        version_documento=1,
        fragmento_texto="Artículo 19 del Estatuto Tributario.",
        puntaje=Decimal(puntaje),
        articulo="19",
    )


@pytest.mark.rf("RF-09")
def test_rf09_borde_exacto_075_no_fundamenta() -> None:
    consulta = ConsultaNormativa.emitir(
        organizacion_id=uuid4(),
        pregunta="¿Aplica el RTE?",
        modelo="gemini-3.5-flash-lite",
        mejor_puntaje="0.75",
    )

    assert consulta.estado_respuesta is EstadoRespuesta.SIN_FUNDAMENTO
    assert consulta.respuesta is None
    assert consulta.citas == ()


@pytest.mark.rf("RF-09")
def test_rf09_cita_no_puede_tener_puntaje_igual_al_umbral() -> None:
    with pytest.raises(ValueError, match="estrictamente mayor"):
        _cita("0.750")


@pytest.mark.rf("RF-08")
def test_rf08_respuesta_fundamentada_exige_cita() -> None:
    with pytest.raises(ValueError, match="al menos una Cita"):
        ConsultaNormativa.emitir(
            organizacion_id=uuid4(),
            pregunta="¿Aplica el RTE?",
            modelo="gemini-3.5-flash-lite",
            mejor_puntaje="0.90",
            respuesta="Sí, aplica.",
        )


@pytest.mark.rf("RF-08")
def test_rf08_respuesta_fundamentada_con_cita_sobre_umbral() -> None:
    consulta = ConsultaNormativa.emitir(
        organizacion_id=uuid4(),
        pregunta="¿Aplica el RTE?",
        modelo="gemini-3.5-flash-lite",
        mejor_puntaje="0.9000",
        citas=[_cita("0.9000")],
        respuesta="Sí, aplica el RTE.",
    )

    assert consulta.estado_respuesta is EstadoRespuesta.FUNDAMENTADA
    assert len(consulta.citas) == 1
    assert consulta.respuesta == "Sí, aplica el RTE."
