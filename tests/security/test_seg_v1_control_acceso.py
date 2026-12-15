"""V1 — Control de acceso roto / escalamiento entre organizaciones (SEG-03, SEG-08).

Pruebas negativas contra OWASP A01 (STRIDE: Spoofing / Elevation of Privilege).
El atacante es un usuario REGISTRADO de la organización A que declara la
organización B (o un rol que no tiene) en las cabeceras de identidad.

Modo antes/después: las pruebas 1–6 atacan vulnerabilidades reales y se
capturan en rojo contra el código sin endurecer (evidencia ``antes``); tras el
control de membresía/rol (SEG-08) quedan en verde (evidencia ``después``). Las
pruebas 7–8 verifican controles ya existentes del agente (constitución III).
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from httpx import AsyncClient

from financia.contexts.identidad_auditoria.domain.usuario import Rol, Usuario
from financia_mcp.auth import cabeceras_api
from financia_mcp.comun import ErrorMCP, Identidad
from financia_mcp.config import MCPSettings
from tests.integration.api_helpers import (
    cabeceras_agente,
    crear_convenio,
    crear_donante,
    crear_gasto,
)
from tests.security.conftest import TOKEN_SERVICIO, Tenant


async def _convenio_de(cliente: AsyncClient, tenant: Tenant) -> dict:
    """Crea donante + convenio + gasto propios del tenant (la víctima)."""

    headers = tenant.cabeceras()
    donante = await crear_donante(cliente, headers)
    convenio = await crear_convenio(
        cliente, headers, donante_id=donante["id"]
    )
    rubro = convenio["rubros"][0]["id"]
    gasto = await crear_gasto(
        cliente,
        headers,
        convenio_id=convenio["id"],
        rubro_id=rubro,
        idempotency_key=f"seg-v1-{uuid4()}",
    )
    return {"donante": donante, "convenio": convenio, "gasto": gasto}


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_lectura_cross_tenant_convenio(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
    tenant_atacante: Tenant,
) -> None:
    """V1 — un usuario registrado de otra organización no puede leer el
    convenio ajeno declarando el tenant víctima en X-Organizacion-Id
    (SEG-03, SEG-08)."""

    datos = await _convenio_de(cliente_api, tenant_valido)
    ataque = tenant_atacante.cabeceras(
        **{"X-Organizacion-Id": str(tenant_valido.organizacion_id)}
    )
    respuesta = await cliente_api.get(
        f"/api/v1/convenios/{datos['convenio']['id']}",
        headers=ataque,
    )
    assert respuesta.status_code == 401, respuesta.text
    # La respuesta no revela si el convenio existe ni por qué falló.
    assert datos["convenio"]["nombre"] not in respuesta.text


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_lectura_cross_tenant_gastos(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
    tenant_atacante: Tenant,
) -> None:
    """V1 — un usuario de otra organización no puede listar los gastos del
    tenant víctima declarando su organización (SEG-03, SEG-08)."""

    datos = await _convenio_de(cliente_api, tenant_valido)
    ataque = tenant_atacante.cabeceras(
        **{"X-Organizacion-Id": str(tenant_valido.organizacion_id)}
    )
    respuesta = await cliente_api.get("/api/v1/gastos", headers=ataque)
    assert respuesta.status_code == 401, respuesta.text
    cuerpo = respuesta.text
    assert datos["gasto"]["id"] not in cuerpo


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_lectura_cross_tenant_auditoria(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
    tenant_atacante: Tenant,
) -> None:
    """V1 — un usuario de otra organización no puede leer la bitácora del
    tenant víctima (RF-13, SEG-03, SEG-08)."""

    datos = await _convenio_de(cliente_api, tenant_valido)
    ataque = tenant_atacante.cabeceras(
        **{"X-Organizacion-Id": str(tenant_valido.organizacion_id)}
    )
    respuesta = await cliente_api.get(
        "/api/v1/auditoria",
        params={"entidad": "Gasto", "entidadId": datos["gasto"]["id"]},
        headers=ataque,
    )
    assert respuesta.status_code == 401, respuesta.text


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_confirmacion_cross_tenant(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
    tenant_atacante: Tenant,
) -> None:
    """V1 — un usuario de otra organización no puede confirmar un gasto del
    tenant víctima: es la mutación financiera más grave (SEG-03, SEG-08)."""

    datos = await _convenio_de(cliente_api, tenant_valido)
    ataque = dict(
        tenant_atacante.cabeceras(
            **{"X-Organizacion-Id": str(tenant_valido.organizacion_id)}
        )
    )
    ataque["Idempotency-Key"] = f"seg-v1-conf-{uuid4()}"
    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{datos['gasto']['id']}/confirmacion",
        headers=ataque,
        json={"rubroId": datos["convenio"]["rubros"][0]["id"]},
    )
    assert respuesta.status_code == 401, respuesta.text
    # El gasto de la víctima sigue Propuesto.
    consulta = await cliente_api.get(
        f"/api/v1/gastos/{datos['gasto']['id']}",
        headers=tenant_valido.cabeceras(),
    )
    assert consulta.json()["estado"] == "Propuesto"


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_escalamiento_rol_por_cabecera(
    cliente_api: AsyncClient,
    sembrador,
) -> None:
    """V1 — un usuario registrado como tesorero no puede actuar como admin
    declarando X-Rol: admin (SEG-03, SEG-08)."""

    tenant = await sembrador.tenant(rol="tesorero")
    respuesta = await cliente_api.post(
        "/api/v1/donantes",
        headers=tenant.cabeceras(**{"X-Rol": "admin"}),
        json={
            "nit": "9001234566",
            "razonSocial": "Donante escalado",
            "tipoDonante": "Empresa",
        },
    )
    assert respuesta.status_code == 401, respuesta.text


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_usuario_inexistente_en_organizacion(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
) -> None:
    """V1 — un UUID de usuario válido pero no registrado no puede actuar en
    la organización (SEG-03, SEG-08)."""

    fantasma = str(uuid4())
    respuesta = await cliente_api.get(
        "/api/v1/convenios",
        headers=tenant_valido.cabeceras(**{"X-User-Id": fantasma}),
    )
    assert respuesta.status_code == 401, respuesta.text


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_agente_no_escala_a_humano(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
) -> None:
    """V1 — el token de servicio fuerza actor Agente: ni X-Actor-Tipo: Humano
    ni X-Scopes con gastos:write permiten confirmar (constitución III,
    SEG-03, SEG-08). Control existente: se verifica que sigue bloqueado."""

    datos = await _convenio_de(cliente_api, tenant_valido)
    ataque = cabeceras_agente(
        tenant_valido.organizacion_id,
        tenant_valido.usuario_id,
        TOKEN_SERVICIO,
    )
    ataque["X-Actor-Tipo"] = "Humano"
    ataque["X-Scopes"] = "gastos:write"
    ataque["Idempotency-Key"] = f"seg-v1-agente-{uuid4()}"
    respuesta = await cliente_api.post(
        f"/api/v1/gastos/{datos['gasto']['id']}/confirmacion",
        headers=ataque,
        json={"rubroId": datos["convenio"]["rubros"][0]["id"]},
    )
    assert respuesta.status_code == 403, respuesta.text
    assert respuesta.json()["codigo"] == "SIN_PERMISO"
    consulta = await cliente_api.get(
        f"/api/v1/gastos/{datos['gasto']['id']}",
        headers=tenant_valido.cabeceras(),
    )
    assert consulta.json()["estado"] == "Propuesto"


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-08")
async def test_v1_mcp_agente_no_confirma() -> None:
    """V1 — registrar_gasto con confirmar=true como Agente recibe 403
    SIN_PERMISO sin llamar a la API (constitución III, SEG-03, SEG-08).
    Control existente: se verifica que sigue bloqueado."""

    from pydantic import SecretStr

    settings = MCPSettings(
        financia_service_token=SecretStr(TOKEN_SERVICIO),
        api_base_url="http://api.test",
    )
    identidad = Identidad(
        organizacion_id=str(uuid4()),
        usuario_id=str(uuid4()),
        rol="tesorero",
        actor_tipo="Agente",
        scopes=frozenset({"gastos:propose", "gastos:read"}),
        request_id="-",
        trace_id="-",
    )
    with pytest.raises(ErrorMCP) as error:
        cabeceras_api(identidad, settings, confirmar=True)
    assert error.value.status == 403
    assert error.value.codigo == "SIN_PERMISO"


@pytest.mark.seg("SEG-08")
@pytest.mark.seg("SEG-12")
async def test_seg08_el_control_de_membresia_es_indispensable(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
    tenant_atacante: Tenant,
    monkeypatch,
) -> None:
    """Regresión (SEG-08, SEG-12) — al retirar el control de membresía, la
    lectura cross-tenant vuelve a triunfar (200).

    Esta prueba no simula un ataque bloqueado: es la comprobación de mutación
    de que el control es carga de prueba. Si ``_usuario_registrado`` dejara de
    validar, ``test_v1_lectura_cross_tenant_convenio`` fallaría y esta prueba
    lo evidencia.
    """

    datos = await _convenio_de(cliente_api, tenant_valido)

    async def _sin_control(request, organizacion_id, usuario_id):
        return Usuario(
            id=usuario_id,
            organizacion_id=organizacion_id,
            nombre="Atacante",
            email="atacante@example.com",
            rol=Rol(tenant_atacante.rol),
            activo=True,
        )

    monkeypatch.setattr(
        "financia.api.deps._usuario_registrado", _sin_control
    )
    ataque = tenant_atacante.cabeceras(
        **{"X-Organizacion-Id": str(tenant_valido.organizacion_id)}
    )
    respuesta = await cliente_api.get(
        f"/api/v1/convenios/{datos['convenio']['id']}",
        headers=ataque,
    )
    assert respuesta.status_code == 200, respuesta.text
    assert respuesta.json()["id"] == datos["convenio"]["id"]
