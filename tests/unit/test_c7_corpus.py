"""Pruebas del corpus versionado y del chunking por artículo (RF-10)."""

from __future__ import annotations

from pathlib import Path

import pytest

from financia.contexts.asesoria_normativa.infrastructure.corpus_loader import (
    CorpusLoader,
)

RAIZ = Path(__file__).resolve().parents[2]
CORPUS = RAIZ / "corpus"


@pytest.mark.rf("RF-10")
def test_c7_corpus_tres_documentos_versionados() -> None:
    documentos = CorpusLoader(CORPUS).cargar()

    assert len(documentos) == 3
    assert {documento.version for documento in documentos} == {1}
    assert [len(documento.fragmentos) for documento in documentos] == [1, 3, 4]
    for documento in documentos:
        assert documento.titulo
        assert documento.tipo_fuente
        assert len(documento.hash_sha256) == 64
        assert documento.fragmentos
        for fragmento in documento.fragmentos:
            assert fragmento.documento_fuente_id == documento.id
            assert fragmento.contenido.strip()
            assert fragmento.articulo
            assert fragmento.seccion and "p. " in fragmento.seccion


@pytest.mark.rf("RF-10")
def test_c7_carga_es_determinista_para_reingesta_idempotente() -> None:
    primera = CorpusLoader(CORPUS).cargar()
    segunda = CorpusLoader(CORPUS).cargar()

    assert [documento.id for documento in primera] == [
        documento.id for documento in segunda
    ]
    assert [
        [fragmento.id for fragmento in documento.fragmentos]
        for documento in primera
    ] == [
        [fragmento.id for fragmento in documento.fragmentos]
        for documento in segunda
    ]
    assert [documento.hash_sha256 for documento in primera] == [
        documento.hash_sha256 for documento in segunda
    ]
