"""Pruebas del candidato T-rn-05: umbral estricto de relevancia."""

from __future__ import annotations

from regla_umbral import FragmentoPuntuado, fundamenta, responder


def test_puntaje_exactamente_umbral_no_fundamenta() -> None:
    fragmento = FragmentoPuntuado(id="f-1", puntaje=0.75)
    assert fundamenta(fragmento) is False
    assert responder([fragmento]) == "SinFundamento"


def test_puntaje_un_epsilon_sobre_el_umbral_fundamenta() -> None:
    fragmento = FragmentoPuntuado(id="f-2", puntaje=0.750001)
    assert fundamenta(fragmento) is True
    assert responder([fragmento]) == "Fundamentada"


def test_corpus_vacio_responde_sin_fundamento() -> None:
    assert responder([]) == "SinFundamento"
