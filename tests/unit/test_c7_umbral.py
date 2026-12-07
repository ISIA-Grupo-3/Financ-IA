"""Pruebas del umbral configurable en el recuperador (RF-08, RF-09)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest

from financia.contexts.asesoria_normativa.application.lexico import (
    puntaje_lexico,
    seleccionar_por_umbral,
)
from financia.contexts.asesoria_normativa.application.ports import (
    FragmentoRecuperado,
)
from financia.contexts.asesoria_normativa.infrastructure.corpus_loader import (
    CorpusLoader,
)
from tests.fixtures.preguntas_normativas import (
    PREGUNTAS_DENTRO,
    PREGUNTAS_FUERA,
)

RAIZ = Path(__file__).resolve().parents[2]


def _fragmento(puntaje: str) -> FragmentoRecuperado:
    return FragmentoRecuperado(
        fragmento_id=uuid4(),
        documento_fuente_id=uuid4(),
        documento_titulo="Documento",
        version_documento=1,
        articulo="Art. 1",
        seccion="p. 1",
        contenido="contenido",
        puntaje=Decimal(puntaje),
    )


@pytest.mark.rf("RF-09")
def test_c7_umbral_configurable_cambia_la_seleccion() -> None:
    candidatos = [_fragmento("0.90"), _fragmento("0.80"), _fragmento("0.74")]

    con_075 = seleccionar_por_umbral(candidatos, Decimal("0.75"))
    con_090 = seleccionar_por_umbral(candidatos, Decimal("0.90"))
    con_095 = seleccionar_por_umbral(candidatos, Decimal("0.95"))

    assert len(con_075) == 2
    assert len(con_090) == 0
    assert len(con_095) == 0
    assert [item.puntaje for item in con_075] == [
        Decimal("0.90"),
        Decimal("0.80"),
    ]


@pytest.mark.rf("RF-08")
def test_c7_lexico_diez_preguntas_dentro_superan_umbral() -> None:
    documentos = CorpusLoader(RAIZ / "corpus").cargar()
    fragmentos = [
        (fragmento, documento)
        for documento in documentos
        for fragmento in documento.fragmentos
    ]

    for pregunta in PREGUNTAS_DENTRO:
        mejor = max(
            puntaje_lexico(pregunta, fragmento.contenido)
            for fragmento, _ in fragmentos
        )
        assert mejor > Decimal("0.75"), (pregunta, mejor)


@pytest.mark.rf("RF-09")
def test_c7_lexico_cuatro_preguntas_fuera_no_superan_umbral() -> None:
    documentos = CorpusLoader(RAIZ / "corpus").cargar()
    fragmentos = [
        (fragmento, documento)
        for documento in documentos
        for fragmento in documento.fragmentos
    ]

    for pregunta in PREGUNTAS_FUERA:
        mejor = max(
            puntaje_lexico(pregunta, fragmento.contenido)
            for fragmento, _ in fragmentos
        )
        assert mejor <= Decimal("0.75"), (pregunta, mejor)
