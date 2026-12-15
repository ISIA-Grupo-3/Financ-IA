"""Esquemas comunes de la API (Problem Details y dinero)."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BaseModel, Field

DineroTexto = Annotated[
    str, Field(pattern=r"^(0|[1-9][0-9]{0,11})\.[0-9]{2}$")
]


class Problem(BaseModel):
    """Problem Details RFC 9457 con los códigos estables del glosario."""

    type: str
    title: str
    status: int
    detail: str
    instance: str
    codigo: str
    request_id: str
    trace_id: str
    errors: list[dict[str, Any]] | None = None


class Pagina(BaseModel):
    page: int
    pageSize: int
    total: int


RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    401: {"model": Problem, "description": "Token ausente o inválido"},
    403: {"model": Problem, "description": "Scope insuficiente"},
    404: {
        "model": Problem,
        "description": "Recurso inexistente o de otra organización",
    },
    409: {"model": Problem, "description": "Conflicto de negocio o idempotencia"},
    422: {"model": Problem, "description": "Solicitud inválida"},
}
