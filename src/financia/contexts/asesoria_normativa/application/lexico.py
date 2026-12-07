"""Recuperación léxica de respaldo cuando el embedding no está disponible.

No sustituye al RAG vectorial: lo degrada de forma explícita y registrable. La
relevancia es la cobertura de términos de la pregunta en el Fragmento, con
raíces de cinco caracteres para tolerar flexiones del español. El umbral sigue
siendo el de INV-NOR-01 (estrictamente mayor que 0,75).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from decimal import Decimal

from financia.contexts.asesoria_normativa.application.ports import (
    FragmentoRecuperado,
)

_STOPWORDS = frozenset(
    {
        "a",
        "al",
        "algo",
        "ante",
        "bajo",
        "cada",
        "como",
        "con",
        "contra",
        "cual",
        "cuales",
        "cuando",
        "de",
        "debe",
        "deben",
        "del",
        "desde",
        "donde",
        "dos",
        "el",
        "ella",
        "en",
        "entre",
        "era",
        "es",
        "esa",
        "ese",
        "eso",
        "esta",
        "este",
        "esto",
        "fue",
        "ha",
        "hacia",
        "hasta",
        "la",
        "las",
        "le",
        "les",
        "lo",
        "los",
        "mas",
        "me",
        "mi",
        "muy",
        "no",
        "nos",
        "o",
        "para",
        "pero",
        "por",
        "puede",
        "pueden",
        "que",
        "quien",
        "se",
        "ser",
        "si",
        "sin",
        "sobre",
        "son",
        "su",
        "sus",
        "te",
        "tiene",
        "tu",
        "un",
        "una",
        "uno",
        "y",
        "ya",
    }
)
_PALABRA = re.compile(r"[a-z0-9]+")


def normalizar(texto: str) -> str:
    """Minúsculas sin tildes para comparar términos del español."""

    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(
        caracter
        for caracter in descompuesto
        if not unicodedata.combining(caracter)
    )


def _raiz(token: str) -> str:
    return token[:5] if len(token) >= 5 else token


def terminos(texto: str) -> frozenset[str]:
    """Raíces de los términos significativos de un texto."""

    return frozenset(
        _raiz(token)
        for token in _PALABRA.findall(normalizar(texto))
        if len(token) >= 3 and token not in _STOPWORDS
    )


def puntaje_lexico(pregunta: str, contenido: str) -> Decimal:
    """Cobertura de los términos de la pregunta en el contenido (0..1)."""

    consulta = terminos(pregunta)
    if not consulta:
        return Decimal("0")
    coincidencias = consulta & terminos(contenido)
    return (Decimal(len(coincidencias)) / Decimal(len(consulta))).quantize(
        Decimal("0.0001")
    )


def seleccionar_por_umbral(
    candidatos: Iterable[FragmentoRecuperado],
    umbral: Decimal,
) -> list[FragmentoRecuperado]:
    """Ordena y conserva solo los Fragmentos que **superan** el umbral.

    El umbral se recibe por parámetro para poder probar su configuración; la
    consulta emitida siempre usa la constante de dominio 0,750 (INV-NOR-01).
    """

    ordenados = sorted(candidatos, key=lambda item: item.puntaje, reverse=True)
    return [item for item in ordenados if item.puntaje > umbral]
