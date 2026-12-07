"""Utilidades de las pruebas de integración de la API C5."""

from __future__ import annotations

from uuid import UUID, uuid4

from httpx import AsyncClient

from financia.shared.domain.nit import digito_verificacion


def nit_valido(numero: str) -> str:
    """Devuelve los 10 dígitos de un NIT con DV módulo 11."""

    return numero + str(digito_verificacion(numero))


def cabeceras(
    organizacion_id: UUID,
    usuario_id: UUID | None = None,
    *,
    rol: str = "tesorero",
    scopes: str | None = None,
) -> dict[str, str]:
    headers = {
        "X-Organizacion-Id": str(organizacion_id),
        "X-User-Id": str(usuario_id or uuid4()),
        "X-Rol": rol,
    }
    if scopes is not None:
        headers["X-Scopes"] = scopes
    return headers


def cabeceras_agente(
    organizacion_id: UUID, usuario_id: UUID, token: str
) -> dict[str, str]:
    return {
        "X-Organizacion-Id": str(organizacion_id),
        "X-User-Id": str(usuario_id),
        "Authorization": f"Bearer {token}",
    }


async def crear_donante(
    cliente: AsyncClient,
    headers: dict[str, str],
    *,
    nit: str | None = None,
    razon_social: str = "Donante de prueba",
) -> dict:
    respuesta = await cliente.post(
        "/api/v1/donantes",
        headers=headers,
        json={
            "nit": nit or nit_valido("900123456"),
            "razonSocial": razon_social,
            "tipoDonante": "Empresa",
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


async def crear_convenio(
    cliente: AsyncClient,
    headers: dict[str, str],
    *,
    donante_id: str,
    monto: str = "10000000.00",
    tope: str = "10000000.00",
    vigencia_inicio: str = "2026-01-01",
    vigencia_fin: str = "2026-12-31",
    porcentaje_administrativo: float = 0.1,
    codigo_rubro: str = "MAT",
) -> dict:
    respuesta = await cliente.post(
        "/api/v1/convenios",
        headers=headers,
        json={
            "donanteId": donante_id,
            "nombre": "Convenio de prueba",
            "monto": monto,
            "vigenciaInicio": vigencia_inicio,
            "vigenciaFin": vigencia_fin,
            "porcentajeAdministrativo": porcentaje_administrativo,
            "rubros": [
                {
                    "codigo": codigo_rubro,
                    "nombre": "Materiales",
                    "tope": tope,
                }
            ],
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


async def crear_gasto(
    cliente: AsyncClient,
    headers: dict[str, str],
    *,
    convenio_id: str,
    rubro_id: str | None = None,
    valor: str = "1000000.00",
    fecha_soporte: str = "2026-06-15",
    es_administrativo: bool = False,
    proveedor_nombre: str = "Proveedor de prueba",
    proveedor_nit: str | None = None,
    idempotency_key: str | None = None,
) -> dict:
    datos = {
        "convenioId": convenio_id,
        "valor": valor,
        "fechaSoporte": fecha_soporte,
        "proveedorNombre": proveedor_nombre,
        "proveedorNit": proveedor_nit or nit_valido("830114539"),
        "esAdministrativo": "true" if es_administrativo else "false",
    }
    if rubro_id is not None:
        datos["rubroId"] = rubro_id
    cabeceras_peticion = dict(headers)
    if idempotency_key is not None:
        cabeceras_peticion["Idempotency-Key"] = idempotency_key
    respuesta = await cliente.post(
        "/api/v1/gastos",
        headers=cabeceras_peticion,
        data=datos,
        files={
            "soporte": (
                "factura.pdf",
                b"%PDF-1.4 soporte de prueba FinancIA",
                "application/pdf",
            )
        },
    )
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()
