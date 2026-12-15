"""Pruebas del candidato T-def-04: motivo de anulación obligatorio."""

from __future__ import annotations

import pytest
from fix_motivo import MotivoAnulacionInvalidoError, validar_motivo_anulacion


@pytest.mark.parametrize("motivo", ["", "   ", "\t\n"])
def test_motivo_vacio_se_rechaza(motivo: str) -> None:
    with pytest.raises(MotivoAnulacionInvalidoError, match="contenido visible"):
        validar_motivo_anulacion(motivo)


def test_normaliza_motivo_con_espacios_sobra() -> None:
    assert (
        validar_motivo_anulacion("  Error de imputación  ")
        == "Error de imputación"
    )


def test_motivo_demasiado_largo_se_rechaza() -> None:
    with pytest.raises(MotivoAnulacionInvalidoError, match="500"):
        validar_motivo_anulacion("x" * 501)
