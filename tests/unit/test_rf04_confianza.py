"""Pruebas de Confianza y PropuestaExtraccion (RF-04, INV-PRO-01)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal
from uuid import uuid4

import pytest

from financia.contexts.asistencia_ia.domain.campo_extraido import CampoExtraido
from financia.contexts.asistencia_ia.domain.confianza import Confianza
from financia.contexts.asistencia_ia.domain.propuesta_extraccion import (
    PropuestaExtraccion,
)


@pytest.mark.rf("RF-04")
def test_rf04_confianza_entre_cero_y_uno() -> None:
    assert Confianza(Decimal("0")).valor == Decimal("0.000")
    assert Confianza(Decimal("1")).valor == Decimal("1.000")
    assert Confianza(Decimal("0.875")).valor == Decimal("0.875")

    with pytest.raises(ValueError, match="entre 0 y 1"):
        Confianza(Decimal("1.001"))
    with pytest.raises(ValueError, match="entre 0 y 1"):
        Confianza(Decimal("-0.001"))


@pytest.mark.rf("RF-04")
def test_rf04_propuesta_es_inmutable_y_registra_modelo_y_prompt() -> None:
    propuesta = PropuestaExtraccion.emitir(
        organizacion_id=uuid4(),
        gasto_id=uuid4(),
        modelo="gemini-3.5-flash-lite",
        version_prompt="extraccion@1.0.0",
        campos=[
            CampoExtraido(
                campo="nit",
                valor="830114539-5",
                confianza=Confianza(Decimal("0.950")),
            ),
            CampoExtraido(
                campo="valor",
                valor="500000.00",
                confianza=Confianza(Decimal("0.880")),
            ),
        ],
    )

    assert propuesta.modelo == "gemini-3.5-flash-lite"
    assert propuesta.version_prompt == "extraccion@1.0.0"
    assert propuesta.campo("nit").confianza.valor == Decimal("0.950")

    with pytest.raises(FrozenInstanceError):
        propuesta.modelo = "otro-modelo"  # type: ignore[misc]


@pytest.mark.rf("RF-04")
def test_rf04_campo_extraido_no_permite_campos_inventados() -> None:
    with pytest.raises(ValueError, match="no permitido"):
        CampoExtraido(
            campo="rut",
            valor="x",
            confianza=Confianza(Decimal("0.5")),
        )
