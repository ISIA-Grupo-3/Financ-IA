"""Pruebas del refactor T-ref-02: contrato de cabeceras_entrada intacto."""

from __future__ import annotations

from types import SimpleNamespace

from refactor_cabeceras import cabeceras_entrada


def test_contexto_none_devuelve_vacio() -> None:
    assert cabeceras_entrada(None) == {}


def test_contexto_sin_request_context_devuelve_vacio() -> None:
    ctx = SimpleNamespace()
    assert cabeceras_entrada(ctx) == {}


def test_request_none_devuelve_vacio() -> None:
    ctx = SimpleNamespace(request_context=SimpleNamespace(request=None))
    assert cabeceras_entrada(ctx) == {}


def test_headers_none_devuelve_vacio() -> None:
    ctx = SimpleNamespace(
        request_context=SimpleNamespace(
            request=SimpleNamespace(headers=None)
        )
    )
    assert cabeceras_entrada(ctx) == {}


def test_normaliza_claves_a_minusculas() -> None:
    ctx = SimpleNamespace(
        request_context=SimpleNamespace(
            request=SimpleNamespace(
                headers={"X-User-Id": "u-1", "X-ROL": "tesorero"}
            )
        )
    )
    assert cabeceras_entrada(ctx) == {"x-user-id": "u-1", "x-rol": "tesorero"}
