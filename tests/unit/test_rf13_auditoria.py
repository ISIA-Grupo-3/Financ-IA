"""Pruebas de la bitácora de solo anexado (RF-13, INV-AUD-01)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from uuid import uuid4

import pytest

from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    ActorTipo,
    RegistroAuditoria,
)


def _registro() -> RegistroAuditoria:
    return RegistroAuditoria(
        id=uuid4(),
        organizacion_id=uuid4(),
        usuario_id=uuid4(),
        actor_tipo=ActorTipo.HUMANO,
        accion="confirmar_gasto",
        entidad="Gasto",
        entidad_id=uuid4(),
        cambios={"estado": "Confirmado"},
        request_id="req-1",
        trace_id="trace-1",
    )


@pytest.mark.rf("RF-13")
def test_rf13_registro_es_inmutable() -> None:
    registro = _registro()

    with pytest.raises(FrozenInstanceError):
        registro.accion = "otra"  # type: ignore[misc]


@pytest.mark.rf("RF-13")
def test_rf13_cambios_no_se_modifican_despues_de_anexar() -> None:
    registro = _registro()

    with pytest.raises(TypeError):
        registro.cambios["estado"] = "Anulado"  # type: ignore[index]


@pytest.mark.rf("RF-13")
def test_rf13_registro_exige_correlacion() -> None:
    with pytest.raises(ValueError, match="request_id"):
        RegistroAuditoria(
            id=uuid4(),
            organizacion_id=uuid4(),
            actor_tipo=ActorTipo.SISTEMA,
            accion="seed",
            entidad="Organizacion",
            entidad_id=uuid4(),
            cambios={},
            request_id=" ",
            trace_id="trace-1",
        )
