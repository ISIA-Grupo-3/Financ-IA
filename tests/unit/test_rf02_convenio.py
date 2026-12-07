"""Pruebas de las invariantes del agregado Convenio (RF-02, RF-07, RF-15)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from financia.contexts.gestion_fondos.domain.convenio import Convenio
from financia.contexts.gestion_fondos.domain.dinero import Dinero
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.shared.domain.errors import (
    FueraDeVigenciaError,
    LimiteAdministrativoError,
    SobreEjecucionError,
)


def _convenio(
    *,
    monto: str = "100000000.00",
    topes: tuple[str, ...] = ("60000000.00", "40000000.00"),
    porcentaje: str = "0.1000",
    inicio: date = date(2026, 1, 1),
    fin: date = date(2026, 12, 31),
) -> Convenio:
    convenio_id = uuid4()
    rubros = [
        Rubro(
            id=uuid4(),
            convenio_id=convenio_id,
            codigo="MAT" if indice == 0 else f"R{indice}",
            nombre=f"Rubro {indice}",
            tope=Dinero.desde(tope),
        )
        for indice, tope in enumerate(topes)
    ]
    return Convenio(
        id=convenio_id,
        organizacion_id=uuid4(),
        donante_id=uuid4(),
        nombre="Convenio de prueba",
        monto=Dinero.desde(monto),
        vigencia=PeriodoVigencia(inicio=inicio, fin=fin),
        creado_por=uuid4(),
        porcentaje_administrativo=Decimal(porcentaje),
        rubros=rubros,
    )


@pytest.mark.rf("RF-02")
def test_rf02_suma_de_topes_mayor_al_monto_es_rechazada() -> None:
    with pytest.raises(ValueError, match="suma de topes"):
        _convenio(topes=("60000000.00", "40000000.01"))


@pytest.mark.rf("RF-02")
def test_rf02_agregar_rubro_que_excede_el_monto_es_rechazado() -> None:
    convenio = _convenio(topes=("60000000.00",))
    rubro = Rubro(
        id=uuid4(),
        convenio_id=convenio.id,
        codigo="EXTRA",
        nombre="Extra",
        tope=Dinero.desde("40000000.01"),
    )

    with pytest.raises(ValueError, match="suma de topes"):
        convenio.agregar_rubro(rubro)


@pytest.mark.rf("RF-02")
def test_rf02_vigencia_invertida_es_rechazada() -> None:
    with pytest.raises(ValueError, match="iniciar después"):
        PeriodoVigencia(inicio=date(2027, 1, 1), fin=date(2026, 1, 1))


@pytest.mark.rf("RF-07")
def test_rf07_sobre_ejecucion_es_bloqueante() -> None:
    convenio = _convenio(monto="6000000.00", topes=("6000000.00",))

    with pytest.raises(SobreEjecucionError):
        convenio.registrar_ejecucion(
            "MAT", Dinero.desde("6000000.01"), date(2026, 6, 1)
        )

    assert convenio.obtener_rubro("MAT").saldo_disponible == Dinero.desde(
        "6000000.00"
    )


@pytest.mark.rf("RF-07")
def test_rf07_borde_del_tope_es_permitido_y_el_siguiente_centavo_no() -> None:
    convenio = _convenio(monto="6000000.00", topes=("6000000.00",))

    convenio.registrar_ejecucion(
        "MAT", Dinero.desde("6000000.00"), date(2026, 6, 1)
    )
    assert convenio.obtener_rubro("MAT").saldo_disponible == Dinero.cero()

    with pytest.raises(SobreEjecucionError):
        convenio.registrar_ejecucion(
            "MAT", Dinero.desde("0.01"), date(2026, 6, 1)
        )


@pytest.mark.rf("RF-07")
@pytest.mark.parametrize("fecha", [date(2025, 12, 31), date(2027, 1, 1)])
def test_rf07_fuera_de_vigencia_es_rechazado(fecha: date) -> None:
    convenio = _convenio()

    with pytest.raises(FueraDeVigenciaError):
        convenio.registrar_ejecucion(
            "MAT", Dinero.desde("1000.00"), fecha
        )


@pytest.mark.rf("RF-07")
def test_rf07_bordes_de_vigencia_son_inclusivos() -> None:
    convenio = _convenio()

    convenio.registrar_ejecucion(
        "MAT", Dinero.desde("1000.00"), date(2026, 1, 1)
    )
    convenio.registrar_ejecucion(
        "MAT", Dinero.desde("1000.00"), date(2026, 12, 31)
    )


@pytest.mark.rf("RF-15")
def test_rf15_limite_administrativo_al_diez_por_ciento() -> None:
    convenio = _convenio(monto="10000000.00", topes=("10000000.00",))

    assert convenio.limite_administrativo == Dinero.desde("1000000.00")

    convenio.registrar_ejecucion(
        "MAT",
        Dinero.desde("1000000.00"),
        date(2026, 6, 1),
        es_administrativo=True,
    )
    assert convenio.ejecutado_administrativo == Dinero.desde("1000000.00")

    with pytest.raises(LimiteAdministrativoError):
        convenio.registrar_ejecucion(
            "MAT",
            Dinero.desde("0.01"),
            date(2026, 6, 1),
            es_administrativo=True,
        )

    assert convenio.ejecutado_administrativo == Dinero.desde("1000000.00")


@pytest.mark.rf("RF-15")
def test_rf15_porcentaje_administrativo_fuera_de_rango_es_rechazado() -> None:
    with pytest.raises(ValueError, match="entre 0 y 1"):
        _convenio(porcentaje="1.01")
