"""Logging JSON estructurado para los procesos de FinancIA."""

from __future__ import annotations

import logging
import sys

import structlog

from financia.shared.observability.redaction import redactar_evento


def configurar_logging(nivel: str = "INFO", *, stream=None) -> None:
    """Configura structlog y logging JSON; stdio del MCP usa stderr."""

    salida = stream or sys.stdout
    nivel_numerico = getattr(logging, nivel.upper(), logging.INFO)
    logging.basicConfig(
        level=nivel_numerico,
        format="%(message)s",
        stream=salida,
        force=True,
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redactar_evento,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(nivel_numerico),
        logger_factory=structlog.PrintLoggerFactory(file=salida),
        cache_logger_on_first_use=True,
    )
