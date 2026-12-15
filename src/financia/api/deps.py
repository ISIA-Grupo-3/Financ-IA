"""Dependencias HTTP: autenticación de desarrollo, tenant y sesión.

La autenticación real del Entregable 2 será JWT; para el prototipo se aceptan
las cabeceras ``X-User-Id``, ``X-Organizacion-Id``, ``X-Rol`` y ``X-Scopes``,
**validadas contra el registro de usuarios** (SEG-08, specs/009): el usuario
debe existir en la organización declarada, estar activo y el rol de la
cabecera debe coincidir con el registrado. El servidor MCP se identifica con
el token de servicio y recibe solo scopes de propuesta/lectura: nunca
``gastos:write`` (constitución III).
"""

from __future__ import annotations

import secrets
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from financia.contexts.asesoria_normativa.application.ports import (
    EmbeddingProvider,
)
from financia.contexts.asesoria_normativa.application.ports import (
    LLMProvider as NormativaLLMProvider,
)
from financia.contexts.asistencia_ia.application.ports import LLMProvider
from financia.contexts.identidad_auditoria.domain.registro_auditoria import (
    ActorTipo,
)
from financia.contexts.identidad_auditoria.domain.usuario import Usuario
from financia.contexts.identidad_auditoria.infrastructure.repositories import (
    UsuarioSqlAlchemyRepository,
)
from financia.shared.domain.errors import (
    NoAutenticadoError,
    SinPermisoError,
)
from financia.shared.infrastructure.config import Settings, get_settings

SCOPES_HUMANO = frozenset(
    {
        "fondos:read",
        "fondos:write",
        "gastos:propose",
        "gastos:write",
        "gastos:read",
        "informes:read",
        "informes:generate",
        "normativa:read",
        "auditoria:read",
    }
)
SCOPES_AGENTE = frozenset(
    {
        "fondos:read",
        "gastos:propose",
        "gastos:read",
        "informes:generate",
        "informes:read",
        "normativa:read",
        "auditoria:read",
    }
)
_ROLES = frozenset({"tesorero", "director", "admin"})


@dataclass(frozen=True, slots=True)
class Actor:
    """Identidad resuelta de la petición, con tenant y scopes."""

    organizacion_id: UUID
    usuario_id: UUID | None
    actor_tipo: ActorTipo
    rol: str
    scopes: frozenset[str]
    request_id: str
    trace_id: str


def _uuid(valor: str | None, nombre: str) -> UUID:
    if not valor:
        raise NoAutenticadoError(f"Falta la cabecera {nombre}.")
    try:
        return UUID(valor)
    except ValueError as exc:
        raise NoAutenticadoError(
            f"La cabecera {nombre} no contiene un UUID válido."
        ) from exc


def _es_token_servicio(authorization: str | None, settings: Settings) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        return False
    recibido = authorization.removeprefix("Bearer ").strip()
    esperado = settings.financia_service_token.get_secret_value()
    return secrets.compare_digest(recibido, esperado)


async def _usuario_registrado(
    request: Request, organizacion_id: UUID, usuario_id: UUID
) -> Usuario | None:
    """Usuario registrado y activo de la organización (SEG-08, specs/009).

    La identidad de cabecera debe estar respaldada por ``identidad.usuarios``:
    usa la sesión de la petición cuando el middleware ya la creó y, si no,
    una consulta corta de solo lectura contra el ``sessionmaker`` de la app.
    """

    repositorio = UsuarioSqlAlchemyRepository
    sesion = getattr(request.state, "db_session", None)
    if sesion is not None:
        return await repositorio(sesion).obtener(organizacion_id, usuario_id)
    fabrica = request.app.state.sessionmaker
    async with fabrica() as propia:
        return await repositorio(propia).obtener(organizacion_id, usuario_id)


async def obtener_actor(request: Request) -> Actor:
    """Resuelve organización, usuario, rol, actor y scopes del request.

    SEG-08 (specs/009, threat-model V1): la organización y el rol declarados
    por cabecera se validan contra el registro de usuarios — un usuario solo
    actúa en su organización y con el rol que tiene registrado. La respuesta
    de rechazo es genérica: no revela si falló la membresía, el estado o el
    rol.
    """

    settings = get_settings()
    organizacion_id = _uuid(
        request.headers.get("X-Organizacion-Id"), "X-Organizacion-Id"
    )

    authorization = request.headers.get("Authorization")
    servicio_cabecera = request.headers.get("X-Service-Token")
    token_servicio = _es_token_servicio(authorization, settings)
    if servicio_cabecera is not None:
        if not secrets.compare_digest(
            servicio_cabecera,
            settings.financia_service_token.get_secret_value(),
        ):
            raise NoAutenticadoError("El token de servicio no es válido.")
        token_servicio = True

    if authorization is not None and not token_servicio:
        raise NoAutenticadoError("El token de servicio no es válido.")

    tipo_cabecera = request.headers.get("X-Actor-Tipo")
    if token_servicio:
        actor_tipo = ActorTipo.AGENTE
        tipo_cabecera = ActorTipo.AGENTE.value
    elif tipo_cabecera is not None:
        try:
            actor_tipo = ActorTipo(tipo_cabecera)
        except ValueError as exc:
            raise NoAutenticadoError(
                "X-Actor-Tipo debe ser Humano, Agente o Sistema."
            ) from exc
    else:
        actor_tipo = ActorTipo.HUMANO

    usuario_texto = request.headers.get("X-User-Id")
    usuario_id = _uuid(usuario_texto, "X-User-Id")

    rol = request.headers.get("X-Rol", "tesorero").lower()
    if rol not in _ROLES:
        raise NoAutenticadoError(
            "X-Rol debe ser tesorero, director o admin."
        )

    # SEG-08: la identidad debe estar respaldada por el registro. El usuario
    # debe existir en la organización declarada, estar activo y el rol de la
    # cabecera debe coincidir con el registrado (el agente MCP actúa en
    # nombre de ese usuario y pasa por la misma validación).
    usuario = await _usuario_registrado(request, organizacion_id, usuario_id)
    if usuario is None or not usuario.activo or usuario.rol.value != rol:
        raise NoAutenticadoError(
            "La identidad no corresponde a un usuario activo de la "
            "organización con ese rol."
        )

    scopes_texto = request.headers.get("X-Scopes")
    if scopes_texto is not None:
        solicitados = frozenset(
            scope.strip() for scope in scopes_texto.split(",") if scope.strip()
        )
        permitidos = SCOPES_AGENTE if actor_tipo is ActorTipo.AGENTE else SCOPES_HUMANO
        scopes = solicitados & permitidos
    else:
        scopes = SCOPES_AGENTE if actor_tipo is ActorTipo.AGENTE else SCOPES_HUMANO

    actor = Actor(
        organizacion_id=organizacion_id,
        usuario_id=usuario_id,
        actor_tipo=actor_tipo,
        rol=rol,
        scopes=scopes,
        request_id=getattr(request.state, "request_id", "-"),
        trace_id=getattr(request.state, "trace_id", "-"),
    )
    request.state.actor = actor
    return actor


def exigir_usuario(actor: Actor) -> UUID:
    """Narrowing tipado: acciones auditables exigen usuario identificado.

    Los routers con scope de escritura registran quién actuó (RF-13); un
    actor sin ``usuario_id`` no puede ejecutarlas. ``requiere_scope`` ya lo
    garantiza para ``gastos:write``; este helper lo hace explícito para el
    resto de escrituras y satisface al verificador de tipos.
    """

    if actor.usuario_id is None:
        raise SinPermisoError(
            "La operación exige un usuario humano identificado."
        )
    return actor.usuario_id


def requiere_scope(*requeridos: str) -> Callable:
    """Dependencia que exige todos los scopes indicados."""

    async def verificar(
        actor: Annotated[Actor, Depends(obtener_actor)],
    ) -> Actor:
        faltantes = [scope for scope in requeridos if scope not in actor.scopes]
        if faltantes:
            raise SinPermisoError(
                "Faltan scopes para la operación: " + ", ".join(faltantes)
            )
        if "gastos:write" in requeridos and (
            actor.actor_tipo is not ActorTipo.HUMANO
            or actor.usuario_id is None
        ):
            raise SinPermisoError(
                "La Confirmación y la anulación son exclusivas de humanos."
            )
        return actor

    return verificar


async def obtener_sesion(request: Request) -> AsyncIterator[AsyncSession]:
    """Entrega la sesión de la petición y deja el commit al middleware."""

    sesion = getattr(request.state, "db_session", None)
    if sesion is not None:
        yield sesion
        return

    fabrica = request.app.state.sessionmaker
    async with fabrica() as propia:
        try:
            yield propia
            await propia.commit()
        except Exception:
            await propia.rollback()
            raise


async def obtener_llm_provider(request: Request) -> LLMProvider:
    """Proveedor LLM del proceso, creado perezosamente con `LLM_MODE`."""

    provider = getattr(request.app.state, "llm_provider", None)
    if provider is None:
        # Import local: la raíz de composición importa adaptadores de varios
        # contextos y no debe ejecutarse al cargar las dependencias HTTP.
        from financia.api.composition import crear_llm_provider

        provider = crear_llm_provider(get_settings())
        request.app.state.llm_provider = provider
    return provider


async def obtener_embedding_provider(request: Request) -> EmbeddingProvider:
    """Proveedor de embeddings del proceso, creado perezosamente."""

    provider = getattr(request.app.state, "embedding_provider", None)
    if provider is None:
        from financia.api.composition import crear_embedding_provider

        provider = crear_embedding_provider(get_settings())
        request.app.state.embedding_provider = provider
    return provider


async def obtener_generador_normativo(
    request: Request,
) -> NormativaLLMProvider:
    """Generador de respuestas normativas del proceso."""

    provider = getattr(request.app.state, "llm_normativo", None)
    if provider is None:
        from financia.api.composition import crear_generador_normativo

        provider = crear_generador_normativo(get_settings())
        request.app.state.llm_normativo = provider
    return provider


ActorDependencia = Annotated[Actor, Depends(obtener_actor)]
SesionDependencia = Annotated[AsyncSession, Depends(obtener_sesion)]
LLMDependencia = Annotated[LLMProvider, Depends(obtener_llm_provider)]
EmbeddingDependencia = Annotated[
    EmbeddingProvider, Depends(obtener_embedding_provider)
]
GeneradorNormativoDependencia = Annotated[
    NormativaLLMProvider, Depends(obtener_generador_normativo)
]
IdempotencyKey = Annotated[
    str | None,
    Header(alias="Idempotency-Key", min_length=1, max_length=100),
]
