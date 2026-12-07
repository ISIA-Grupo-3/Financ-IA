"""Punto de entrada ASGI: `uvicorn financia.main:app`."""

from financia.api.app import create_app

app = create_app()
