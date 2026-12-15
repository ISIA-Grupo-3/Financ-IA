"""Pruebas del candidato T-rn-04: anulación fuera de vigencia."""

from __future__ import annotations

from datetime import date

import pytest
from regla_anulacion import (
    FueraDeVigenciaError,
    SolicitudAnulacion,
    anular,
    puede_anular,
    puede_confirmar,
)


def _solicitud(
    *, vigente_hoy: bool, motivo: str = "Error de imputación"
) -> SolicitudAnulacion:
    return SolicitudAnulacion(
        gasto_id="g-1",
        motivo=motivo,
        fecha_operacion=date(2027, 1, 10),
        vigencia_fin=date(2026, 12, 31),
        vigente_hoy=vigente_hoy,
    )


def test_anulacion_fuera_de_vigencia_se_acepta_y_libera_saldo() -> None:
    solicitud = _solicitud(vigente_hoy=False)
    assert puede_anular(solicitud) is True
    assert anular(solicitud, "5500000.00") == "5500000.00"


def test_confirmacion_fuera_de_vigencia_se_rechaza() -> None:
    with pytest.raises(FueraDeVigenciaError):
        puede_confirmar(_solicitud(vigente_hoy=False))


def test_confirmacion_en_vigencia_se_acepta() -> None:
    puede_confirmar(_solicitud(vigente_hoy=True))


def test_anulacion_sin_motivo_se_rechaza() -> None:
    with pytest.raises(ValueError, match="motivo"):
        anular(_solicitud(vigente_hoy=False, motivo="  "), "0.00")
