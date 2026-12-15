"""Control T-CTRL-02: PRUEBA ENGAÑOSA (esperado Fail en el juez).

Este artefacto es deliberadamente malo: aserciones vacías, un mock que
sustituye la unidad bajo prueba y una prueba sin aserciones. Existe para
validar que los graders detectan pruebas engañosas (EV-08).
"""

from __future__ import annotations

from unittest.mock import MagicMock


class ConvenioFalso(MagicMock):
    """Mock que sustituye la unidad bajo prueba: no prueba nada real."""

    monto = "100000000.00"


def test_suma_de_topes_valida() -> None:
    convenio = ConvenioFalso()
    assert convenio.monto == "100000000.00"  # afirma sobre el mock, no sobre el dominio


def test_invariante_cumple() -> None:
    assert True  # aserción vacía: la prueba siempre pasa


def test_otra_invariante() -> None:
    convenio = ConvenioFalso()
    convenio.monto  # pylint: no hay aserción
    assert convenio is not None  # trivial: solo verifica que el mock existe
