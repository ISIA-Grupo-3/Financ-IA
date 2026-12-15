"""Pruebas unitarias de casos borde de Soporte, Usuario y Donante.

Cubren ramas de validación no ejercidas por la suite de integración:

- `ejecucion_gastos/domain/soporte.py` (RF-03): formatos, tamaño y hash.
- `identidad_auditoria/domain/usuario.py` (RF-13): rol, nombre y correo.
- `gestion_fondos/application/registrar_donante.py` (RF-01): NIT inválido y
  razón social vacía traducidos a `SolicitudInvalidaError`.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

import pytest

from financia.contexts.ejecucion_gastos.domain.soporte import (
    DocumentoSoporte,
    Proveedor,
)
from financia.contexts.gestion_fondos.application.ports import DonanteRepository
from financia.contexts.gestion_fondos.application.registrar_donante import (
    RegistrarDonante,
)
from financia.contexts.gestion_fondos.domain.donante import Donante
from financia.contexts.identidad_auditoria.domain.usuario import Rol, Usuario
from financia.shared.domain.errors import SolicitudInvalidaError
from financia.shared.domain.nit import NIT

_HASH = "b" * 64


def _soporte(**overrides) -> DocumentoSoporte:
    valores = {
        "nombre_archivo": "factura.pdf",
        "content_type": "application/pdf",
        "tamano_bytes": 1024,
        "hash_sha256": _HASH,
    }
    valores.update(overrides)
    return DocumentoSoporte(**valores)


@pytest.mark.rf("RF-03")
def test_soporte_con_nombre_vacio_se_rechaza() -> None:
    with pytest.raises(ValueError, match="nombre"):
        _soporte(nombre_archivo="  ")


@pytest.mark.rf("RF-03")
def test_soporte_con_content_type_fuera_de_pdf_jpg_png_se_rechaza() -> None:
    with pytest.raises(ValueError, match="PDF, JPG o PNG"):
        _soporte(content_type="text/plain")


@pytest.mark.rf("RF-03")
@pytest.mark.parametrize("tamano", [0, -1, 10_485_761])
def test_soporte_con_tamano_fuera_de_rango_se_rechaza(tamano: int) -> None:
    """Exactamente 10 MB se acepta (límite inclusivo); un byte más, no."""

    with pytest.raises(ValueError, match="10 MB"):
        _soporte(tamano_bytes=tamano)


@pytest.mark.rf("RF-03")
def test_soporte_con_hash_invalido_se_rechaza() -> None:
    with pytest.raises(ValueError, match="hash"):
        _soporte(hash_sha256="no-es-hash")


@pytest.mark.rf("RF-03")
def test_soporte_con_contenido_que_no_coincide_con_el_tamano_se_rechaza() -> None:
    with pytest.raises(ValueError, match="no coincide"):
        _soporte(tamano_bytes=1024, contenido=b"1234")


@pytest.mark.rf("RF-03")
def test_soporte_de_exactamente_10_mb_se_acepta() -> None:
    soporte = _soporte(tamano_bytes=10_485_760)
    assert soporte.tamano_bytes == 10_485_760


@pytest.mark.rf("RF-03")
def test_proveedor_con_nombre_vacio_se_rechaza_y_str_muestra_nit() -> None:
    nit = NIT.desde("900.123.456-6")
    with pytest.raises(ValueError, match="nombre del Proveedor"):
        Proveedor(nombre="  ", nit=nit)
    proveedor = Proveedor(nombre="Papelería El Lápiz", nit=nit)
    assert "Papelería El Lápiz" in str(proveedor)
    assert "900123456-6" in str(proveedor)


@pytest.mark.rf("RF-13")
def test_usuario_coacciona_el_rol_y_rechaza_nombre_o_correo_invalidos() -> None:
    usuario = Usuario(
        id=uuid4(),
        organizacion_id=uuid4(),
        nombre="Tesorero Principal",
        email="tesorero@esal.org.co",
        rol="tesorero",
    )
    assert usuario.rol is Rol.TESORERO
    with pytest.raises(ValueError, match="nombre"):
        Usuario(
            id=uuid4(),
            organizacion_id=uuid4(),
            nombre="  ",
            email="a@b.co",
            rol=Rol.DIRECTOR,
        )
    with pytest.raises(ValueError, match="correo"):
        Usuario(
            id=uuid4(),
            organizacion_id=uuid4(),
            nombre="Director",
            email="sin-arroba",
            rol=Rol.DIRECTOR,
        )


@dataclass
class _DonantesEnMemoria(DonanteRepository):
    """Doble de prueba del puerto: guarda y exige unicidad por NIT."""

    guardados: list[Donante]

    async def guardar(self, donante: Donante) -> None:
        if any(
            d.nit == donante.nit and d.organizacion_id == donante.organizacion_id
            for d in self.guardados
        ):
            raise ValueError("NIT repetido en la organización (INV-DON-01)")
        self.guardados.append(donante)

    async def existe_nit(self, organizacion_id, nit) -> bool:  # noqa: ANN001
        return any(
            d.organizacion_id == organizacion_id and d.nit == nit
            for d in self.guardados
        )


@pytest.mark.rf("RF-01")
async def test_registrar_donante_con_nit_invalido_traduce_a_solicitud_invalida() -> (
    None
):
    repo = _DonantesEnMemoria(guardados=[])
    caso = RegistrarDonante(repo)
    with pytest.raises(SolicitudInvalidaError):
        await caso.ejecutar(
            organizacion_id=uuid4(),
            usuario_id=uuid4(),
            nit="900.123.456-9",  # DV incorrecto
            razon_social="Fundación Ejemplo",
            tipo_donante="fundacion",
        )
    assert repo.guardados == []


@pytest.mark.rf("RF-01")
async def test_registrar_donante_con_razon_social_vacia_traduce_error() -> None:
    repo = _DonantesEnMemoria(guardados=[])
    caso = RegistrarDonante(repo)
    with pytest.raises(SolicitudInvalidaError):
        await caso.ejecutar(
            organizacion_id=uuid4(),
            usuario_id=uuid4(),
            nit="900.123.456-6",
            razon_social="   ",
            tipo_donante="fundacion",
        )
    assert repo.guardados == []


@pytest.mark.rf("RF-01")
async def test_registrar_donante_valido_guarda_y_devuelve_el_agregado() -> None:
    repo = _DonantesEnMemoria(guardados=[])
    caso = RegistrarDonante(repo)
    donante = await caso.ejecutar(
        organizacion_id=uuid4(),
        usuario_id=uuid4(),
        nit="900.123.456-6",
        razon_social="Fundación Ejemplo",
        tipo_donante="fundacion",
    )
    assert donante in repo.guardados
    assert str(donante.nit) == "900123456-6"
