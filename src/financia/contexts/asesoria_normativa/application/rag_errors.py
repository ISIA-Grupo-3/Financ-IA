"""Errores del puerto de embeddings y de la ingesta del corpus."""

from __future__ import annotations


class EmbeddingError(RuntimeError):
    """El proveedor de embeddings no está disponible o devolvió un vector inválido."""


class GeneracionError(RuntimeError):
    """El proveedor de generación no está disponible o devolvió texto vacío."""


class VersionCorpusInvalidaError(ValueError):
    """Una versión ya publicada cambió de contenido sin subir `version`."""
