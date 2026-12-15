"""Pruebas unitarias de casos borde del agregado Convenio (RF-02, RF-15).

Cubren las ramas de validación de `gestion_fondos/domain/convenio.py` que la
suite de integración no ejercita: porcentajes administrativos inválidos,
versión negativa, rubros de otro Convenio, códigos duplicados y fechas que no
son de negocio. Trazan INV-CON-01, INV-CON-03 e INV-CON-04.
"""

from __future__ import annotations

from datetime import date, datetime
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
)


def _rubro(
    convenio_id,
    codigo: str = "R1",
    tope: str = "1000000.00",
    ejecutado: str = "0.00",
) -> Rubro:
    return Rubro(
        id=uuid4(),
        convenio_id=convenio_id,
        codigo=codigo,
        nombre=f"Rubro {codigo}",
        tope=Dinero.desde(tope),
        ejecutado=Dinero.desde(ejecutado),
    )


def _convenio(**overrides) -> Convenio:
    valores = {
        "id": uuid4(),
        "organizacion_id": uuid4(),
        "donante_id": uuid4(),
        "nombre": "Convenio RTE 2026",
        "monto": Dinero.desde("10000000.00"),
        "vigencia": PeriodoVigencia(
            inicio=date(2026, 1, 1), fin=date(2026, 12, 31)
        ),
        "creado_por": uuid4(),
    }
    valores.update(overrides)
    return Convenio(**valores)


@pytest.mark.rf("RF-02")
def test_convenio_con_nombre_vacio_se_rechaza() -> None:
    with pytest.raises(ValueError, match="nombre"):
        _convenio(nombre="   ")


@pytest.mark.rf("RF-02")
def test_convenio_con_version_negativa_se_rechaza() -> None:
    with pytest.raises(ValueError, match="versión"):
        _convenio(version=-1)


@pytest.mark.rf("RF-15")
def test_convenio_con_ejecutado_administrativo_sobre_el_limite_se_rechaza() -> None:
    """INV-CON-04: lo ejecutado administrativo no puede superar el 10 %."""

    with pytest.raises(LimiteAdministrativoError):
        _convenio(
            ejecutado_administrativo=Dinero.desde("1000000.01"),
        )


@pytest.mark.rf("RF-15")
@pytest.mark.parametrize(
    "porcentaje",
    ["1.0001", "-0.01", "abc", "0.12345"],
)
def test_convenio_con_porcentaje_administrativo_invalido_se_rechaza(
    porcentaje: str,
) -> None:
    with pytest.raises(ValueError, match="orcentaje"):
        _convenio(porcentaje_administrativo=porcentaje)


@pytest.mark.rf("RF-15")
def test_convenio_normaliza_el_porcentaje_a_cuatro_decimales() -> None:
    convenio = _convenio(porcentaje_administrativo="0.1234")
    assert convenio.porcentaje_administrativo == Decimal("0.1234")
    assert convenio.limite_administrativo == Dinero.desde("1234000.00")


@pytest.mark.rf("RF-02")
def test_convenio_con_rubro_de_otro_convenio_se_rechaza() -> None:
    convenio = _convenio()
    with pytest.raises(ValueError, match="otro Convenio"):
        _convenio(rubros=[_rubro(convenio.id)])


@pytest.mark.rf("RF-02")
def test_convenio_con_codigos_de_rubro_duplicados_se_rechaza() -> None:
    convenio_id = uuid4()
    with pytest.raises(ValueError, match="únicos"):
        _convenio(
            id=convenio_id,
            rubros=[
                _rubro(convenio_id, codigo="R1"),
                _rubro(convenio_id, codigo="R1"),
            ],
        )


@pytest.mark.rf("RF-02")
def test_agregar_rubro_de_otro_convenio_se_rechaza() -> None:
    convenio = _convenio()
    with pytest.raises(ValueError, match="otro Convenio"):
        convenio.agregar_rubro(_rubro(uuid4()))


@pytest.mark.rf("RF-02")
def test_agregar_rubro_con_codigo_duplicado_se_rechaza() -> None:
    convenio = _convenio()
    convenio.agregar_rubro(_rubro(convenio.id, codigo="R1"))
    with pytest.raises(ValueError, match="Ya existe el Rubro R1"):
        convenio.agregar_rubro(_rubro(convenio.id, codigo="R1"))


@pytest.mark.rf("RF-02")
def test_obtener_rubro_inexistente_lanza_error() -> None:
    convenio = _convenio()
    with pytest.raises(ValueError, match="No existe el Rubro"):
        convenio.obtener_rubro("R99")


@pytest.mark.rf("RF-07")
def test_validar_fecha_soporte_rechaza_datetime_que_no_es_fecha_de_negocio() -> None:
    """INV-CON-03: la fecha del Soporte es de negocio (`date`), no timestamp."""

    convenio = _convenio()
    with pytest.raises(ValueError, match="fecha de negocio"):
        convenio.validar_fecha_soporte(datetime(2026, 6, 1, 12, 0, 0))


@pytest.mark.rf("RF-07")
def test_validar_fecha_soporte_fuera_de_vigencia_lanza_error_de_dominio() -> None:
    convenio = _convenio()
    with pytest.raises(FueraDeVigenciaError):
        convenio.validar_fecha_soporte(date(2027, 1, 1))
