"""Pruebas unitarias de casos borde del agregado DocumentoFuente (RF-10).

Cubren las ramas de validación de
`asesoria_normativa/domain/documento_fuente.py` que la suite de integración
no ejercita: título y tipo vacíos, versión y hash inválidos, fragmentos de
otra versión, órdenes duplicados y embeddings con dimensiones incorrectas.
Trazan INV-DOC-01.
"""

from __future__ import annotations

import hashlib
from datetime import date
from uuid import uuid4

import pytest

from financia.contexts.asesoria_normativa.domain.documento_fuente import (
    DIMENSIONES_EMBEDDING,
    DocumentoFuente,
    Fragmento,
)

_HASH = "a" * 64


def _fragmento(
    documento_id,
    orden: int = 1,
    contenido: str = "Artículo 19: donaciones deducibles.",
    embedding: tuple[float, ...] = (),
) -> Fragmento:
    return Fragmento(
        id=uuid4(),
        documento_fuente_id=documento_id,
        orden=orden,
        contenido=contenido,
        embedding=embedding,
    )


def _documento(**overrides) -> DocumentoFuente:
    valores = {
        "id": uuid4(),
        "titulo": "Estatuto Tributario",
        "tipo_fuente": "ley",
        "version": 1,
        "vigente_desde": date(2026, 1, 1),
        "hash_sha256": _HASH,
    }
    valores.update(overrides)
    return DocumentoFuente(**valores)


@pytest.mark.rf("RF-10")
def test_documento_con_titulo_vacio_se_rechaza() -> None:
    with pytest.raises(ValueError, match="título"):
        _documento(titulo="  ")


@pytest.mark.rf("RF-10")
def test_documento_con_tipo_de_fuente_vacio_se_rechaza() -> None:
    with pytest.raises(ValueError, match="tipo de fuente"):
        _documento(tipo_fuente="")


@pytest.mark.rf("RF-10")
def test_documento_con_version_menor_que_uno_se_rechaza() -> None:
    with pytest.raises(ValueError, match="versión"):
        _documento(version=0)


@pytest.mark.rf("RF-10")
def test_documento_con_hash_sha256_invalido_se_rechaza() -> None:
    with pytest.raises(ValueError, match="hash"):
        _documento(hash_sha256="xyz")


@pytest.mark.rf("RF-10")
def test_documento_con_fragmento_de_otra_version_se_rechaza() -> None:
    """INV-DOC-01: el Fragmento pertenece a una sola versión del documento."""

    documento_id = uuid4()
    with pytest.raises(ValueError, match="INV-DOC-01"):
        _documento(id=documento_id, fragmentos=[_fragmento(uuid4())])


@pytest.mark.rf("RF-10")
def test_documento_con_ordenes_de_fragmento_duplicados_se_rechaza() -> None:
    documento_id = uuid4()
    with pytest.raises(ValueError, match="único"):
        _documento(
            id=documento_id,
            fragmentos=[
                _fragmento(documento_id, orden=1),
                _fragmento(documento_id, orden=1),
            ],
        )


@pytest.mark.rf("RF-10")
def test_fragmento_con_orden_invalido_o_contenido_vacio_se_rechaza() -> None:
    documento_id = uuid4()
    with pytest.raises(ValueError, match="orden"):
        _fragmento(documento_id, orden=0)
    with pytest.raises(ValueError, match="vacío"):
        _fragmento(documento_id, contenido="   ")


@pytest.mark.rf("RF-10")
def test_fragmento_con_embedding_de_dimensiones_incorrectas_se_rechaza() -> None:
    documento_id = uuid4()
    with pytest.raises(ValueError, match="768"):
        _fragmento(documento_id, embedding=(0.1, 0.2))


@pytest.mark.rf("RF-10")
def test_crear_religa_los_fragmentos_al_documento_y_conserva_sus_ids() -> None:
    """`DocumentoFuente.crear` re-liga fragmentos huérfanos a la nueva versión."""

    fragmento = _fragmento(uuid4())
    documento = DocumentoFuente.crear(
        titulo="Estatuto Tributario",
        tipo_fuente="ley",
        version=2,
        vigente_desde=date(2026, 6, 1),
        hash_sha256=hashlib.sha256(b"v2").hexdigest(),
        fragmentos=[fragmento],
    )
    assert documento.version == 2
    assert len(documento.fragmentos) == 1
    ligado = documento.fragmentos[0]
    assert ligado.documento_fuente_id == documento.id
    assert ligado.id == fragmento.id
    assert ligado.orden == fragmento.orden
    assert ligado.contenido == fragmento.contenido


@pytest.mark.rf("RF-10")
def test_embedding_valido_de_768_dimensiones_se_acepta() -> None:
    documento_id = uuid4()
    fragmento = _fragmento(
        documento_id, embedding=tuple(0.01 for _ in range(DIMENSIONES_EMBEDDING))
    )
    assert len(fragmento.embedding) == DIMENSIONES_EMBEDDING
