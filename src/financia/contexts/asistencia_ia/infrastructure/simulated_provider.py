"""Adaptador simulado determinista para pruebas y demostración local.

Se activa exclusivamente con `LLM_MODE=simulated`; no es un fallback de
producción. La salida depende del SHA-256 del archivo y de un pequeño mapa de
fixtures con nombre conocido, de modo que dos corridas produzcan lo mismo.
"""

from __future__ import annotations

import hashlib
import time
from datetime import date
from decimal import Decimal

from financia.contexts.asistencia_ia.application.llm_contracts import (
    CampoFecha,
    CampoItems,
    CampoNit,
    CampoTexto,
    CampoValor,
    ExtraccionRealizada,
    ExtraccionSoportada,
    ItemExtraido,
    SolicitudExtraccion,
)
from financia.contexts.asistencia_ia.infrastructure.prompt_loader import (
    PromptLoader,
)
from financia.shared.domain.nit import NIT, digito_verificacion


def _nit_desde_semilla(semilla: str) -> str:
    numero = f"{int(semilla[:12], 16) % 1_000_000_000:09d}"
    return NIT(f"{numero}{digito_verificacion(numero)}").valor


class SimulatedAdapter:
    """Proveedor determinista, sin red y sin consumo de cuota."""

    proveedor = "simulado"

    def __init__(self, *, prompt_loader: PromptLoader | None = None) -> None:
        self.modelo = "simulado-determinista"
        prompt = (prompt_loader or PromptLoader()).cargar()
        self.version_prompt = prompt.version
        self.prompt_hash = prompt.hash_sha256

    async def extraer(
        self, solicitud: SolicitudExtraccion
    ) -> ExtraccionRealizada:
        inicio = time.perf_counter()
        sha = hashlib.sha256(solicitud.contenido).hexdigest()
        nombre = solicitud.nombre_archivo.lower()
        confianza_fecha = 0.93
        if "ilegible" in nombre:
            confianza_fecha = 0.62

        if "materiales" in nombre:
            datos = ExtraccionSoportada(
                proveedor=CampoTexto(
                    valor="Ferretería Central S.A.S.", confianza=0.96
                ),
                nit=CampoNit(valor="9001234566", confianza=0.98),
                fecha=CampoFecha(
                    valor=date(2026, 6, 15), confianza=confianza_fecha
                ),
                valor=CampoValor(valor=Decimal("500000.00"), confianza=0.99),
                items=CampoItems(
                    valor=[
                        ItemExtraido(
                            descripcion="Cemento gris 50 kg",
                            cantidad=Decimal("10"),
                            valor=Decimal("500000.00"),
                        )
                    ],
                    confianza=0.91,
                ),
            )
        elif "transporte" in nombre:
            datos = ExtraccionSoportada(
                proveedor=CampoTexto(
                    valor="Transportes del Norte S.A.S.", confianza=0.95
                ),
                nit=CampoNit(valor="8301145395", confianza=0.97),
                fecha=CampoFecha(
                    valor=date(2026, 7, 1), confianza=confianza_fecha
                ),
                valor=CampoValor(valor=Decimal("850000.00"), confianza=0.98),
                items=CampoItems(
                    valor=[
                        ItemExtraido(
                            descripcion="Flete municipio rural",
                            cantidad=Decimal("1"),
                            valor=Decimal("850000.00"),
                        )
                    ],
                    confianza=0.90,
                ),
            )
        elif "servicios" in nombre:
            datos = ExtraccionSoportada(
                proveedor=CampoTexto(
                    valor="Servicios Integrales Andinos", confianza=0.94
                ),
                nit=CampoNit(valor="9012345673", confianza=0.96),
                fecha=CampoFecha(
                    valor=date(2026, 8, 10), confianza=confianza_fecha
                ),
                valor=CampoValor(valor=Decimal("1200000.00"), confianza=0.97),
                items=CampoItems(
                    valor=[
                        ItemExtraido(
                            descripcion="Aseo y cafetería",
                            cantidad=Decimal("1"),
                            valor=Decimal("1200000.00"),
                        )
                    ],
                    confianza=0.89,
                ),
            )
        else:
            valor = Decimal(
                int(sha[:6], 16) % 900_000 + 100_000
            ).quantize(Decimal("0.01"))
            datos = ExtraccionSoportada(
                proveedor=CampoTexto(
                    valor="Proveedor simulado", confianza=0.90
                ),
                nit=CampoNit(
                    valor=_nit_desde_semilla(sha), confianza=0.92
                ),
                fecha=CampoFecha(
                    valor=date(2026, 6, 15), confianza=confianza_fecha
                ),
                valor=CampoValor(valor=valor, confianza=0.95),
                items=CampoItems(
                    valor=[
                        ItemExtraido(
                            descripcion="Ítem simulado",
                            cantidad=Decimal("1"),
                            valor=valor,
                        )
                    ],
                    confianza=0.88,
                ),
            )

        return ExtraccionRealizada(
            datos=datos,
            modelo=self.modelo,
            version_prompt=self.version_prompt,
            prompt_hash=self.prompt_hash,
            desde_cache=False,
            latencia_ms=round((time.perf_counter() - inicio) * 1000, 2),
            archivo_sha256=sha,
        )
