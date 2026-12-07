"""Objetos de valor `Soporte` y `Proveedor` (EjecucionGastos).

RF-03: formatos PDF, JPG y PNG de hasta 10 MB. INV-GAS-01: un Gasto
Confirmado exige Soporte.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from financia.shared.domain.nit import NIT

CONTENT_TYPES_SOPORTE = frozenset(
    {"application/pdf", "image/jpeg", "image/png"}
)
TAMANO_MAXIMO_SOPORTE = 10_485_760
_HASH = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True, slots=True)
class DocumentoSoporte:
    """Documento que prueba el Gasto: factura, cuenta de cobro o recibo."""

    nombre_archivo: str
    content_type: str
    tamano_bytes: int
    hash_sha256: str
    contenido: bytes | None = None

    def __post_init__(self) -> None:
        if not self.nombre_archivo.strip():
            raise ValueError("El nombre del Soporte no puede estar vacío")
        if self.content_type not in CONTENT_TYPES_SOPORTE:
            raise ValueError(
                "El Soporte debe ser PDF, JPG o PNG "
                f"(recibido: {self.content_type})"
            )
        if self.tamano_bytes <= 0 or self.tamano_bytes > TAMANO_MAXIMO_SOPORTE:
            raise ValueError("El Soporte debe pesar entre 1 byte y 10 MB")
        if not _HASH.match(self.hash_sha256):
            raise ValueError("El hash SHA-256 del Soporte no es válido")
        if self.contenido is not None and len(self.contenido) != self.tamano_bytes:
            raise ValueError("El tamaño declarado no coincide con el contenido")


@dataclass(frozen=True, slots=True)
class Proveedor:
    """Tercero que emite el Soporte del Gasto."""

    nombre: str
    nit: NIT

    def __post_init__(self) -> None:
        if not self.nombre.strip():
            raise ValueError("El nombre del Proveedor no puede estar vacío")

    def __str__(self) -> str:
        return f"Proveedor({self.nombre}, NIT {self.nit})"
