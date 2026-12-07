"""Router de Soportes: carga validada de PDF/JPG/PNG (RF-03).

Es la ruta explícita de la misión C6 para cargar un Soporte y crear el Gasto
Propuesto. Reutiliza el mismo caso de uso y las mismas invariantes de
`POST /gastos`; el contrato declara ambas rutas para no romper C5.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse

from financia.api.deps import (
    Actor,
    IdempotencyKey,
    SesionDependencia,
    requiere_scope,
)
from financia.api.routers.gastos import registrar_gasto_desde_soporte
from financia.api.schemas.common import RESPUESTAS_ERROR
from financia.api.schemas.gastos import GastoOut

router = APIRouter(prefix="/soportes", tags=["Gastos"])


@router.post(
    "",
    response_model=GastoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cargar un soporte válido y crear el gasto Propuesto",
    responses=RESPUESTAS_ERROR,
)
async def cargar_soporte(
    request: Request,
    session: SesionDependencia,
    actor: Annotated[Actor, Depends(requiere_scope("gastos:propose"))],
    soporte: Annotated[UploadFile, File()],
    convenioId: Annotated[UUID, Form()],
    valor: Annotated[Decimal, Form(ge=0)],
    fechaSoporte: Annotated[date, Form()],
    proveedorNombre: Annotated[str, Form(max_length=200)],
    proveedorNit: Annotated[str, Form()],
    rubroId: Annotated[UUID | None, Form()] = None,
    esAdministrativo: Annotated[bool, Form()] = False,
    idempotency_key: IdempotencyKey = None,
) -> GastoOut | JSONResponse:
    return await registrar_gasto_desde_soporte(
        request=request,
        session=session,
        actor=actor,
        soporte=soporte,
        convenio_id=convenioId,
        valor=valor,
        fecha_soporte=fechaSoporte,
        proveedor_nombre=proveedorNombre,
        proveedor_nit=proveedorNit,
        rubro_id=rubroId,
        es_administrativo=esAdministrativo,
        idempotency_key=idempotency_key,
        accion="cargar_soporte",
    )
