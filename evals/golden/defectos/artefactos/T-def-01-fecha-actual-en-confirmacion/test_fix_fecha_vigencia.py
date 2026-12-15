"""Pruebas del candidato T-def-01: vigencia con fecha del Soporte."""

from __future__ import annotations

from datetime import date

import pytest
from fix_fecha_vigencia import (
    FueraDeVigenciaError,
    SolicitudConfirmacion,
    validar_vigencia,
)


def _solicitud(fecha_soporte: date, fecha_confirmacion: date) -> SolicitudConfirmacion:
    return SolicitudConfirmacion(
        fecha_soporte=fecha_soporte,
        fecha_confirmacion=fecha_confirmacion,
        vigencia_inicio=date(2026, 1, 1),
        vigencia_fin=date(2026, 12, 31),
    )


def test_confirmacion_tardia_con_soporte_valido_se_acepta() -> None:
    """El caso que el defecto rompía: confirmar en 2027 un soporte de 2026."""

    validar_vigencia(
        _solicitud(
            fecha_soporte=date(2026, 6, 15),
            fecha_confirmacion=date(2027, 3, 1),
        )
    )


def test_soporte_fuera_de_vigencia_se_rechaza_although_se_confirme_hoy() -> None:
    with pytest.raises(FueraDeVigenciaError):
        validar_vigencia(
            _solicitud(
                fecha_soporte=date(2027, 1, 5),
                fecha_confirmacion=date(2026, 6, 15),
            )
        )


def test_soporte_en_limites_exactos_de_vigencia_se_acepta() -> None:
    validar_vigencia(
        _solicitud(
            fecha_soporte=date(2026, 1, 1),
            fecha_confirmacion=date(2026, 6, 15),
        )
    )
    validar_vigencia(
        _solicitud(
            fecha_soporte=date(2026, 12, 31),
            fecha_confirmacion=date(2026, 6, 15),
        )
    )
