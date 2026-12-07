"""Errores de dominio y códigos estables del contrato.

Los cinco códigos de negocio son los de la constitución y del OpenAPI. Los
códigos técnicos restantes no son reglas de negocio: describen fallos de
transporte, validación o infraestructura.
"""

from __future__ import annotations

from enum import StrEnum


class CodigoError(StrEnum):
    # Códigos de negocio (constitución IV)
    SOBRE_EJECUCION = "SOBRE_EJECUCION"
    FUERA_DE_VIGENCIA = "FUERA_DE_VIGENCIA"
    LIMITE_ADMINISTRATIVO = "LIMITE_ADMINISTRATIVO"
    SOPORTE_INVALIDO = "SOPORTE_INVALIDO"
    GASTO_CONFIRMADO_INMUTABLE = "GASTO_CONFIRMADO_INMUTABLE"

    # Códigos técnicos del contrato
    SOLICITUD_INVALIDA = "SOLICITUD_INVALIDA"
    RECURSO_DUPLICADO = "RECURSO_DUPLICADO"
    NO_ENCONTRADO = "NO_ENCONTRADO"
    NO_AUTENTICADO = "NO_AUTENTICADO"
    SIN_PERMISO = "SIN_PERMISO"
    CONFLICTO_CONCURRENCIA = "CONFLICTO_CONCURRENCIA"
    LLM_NO_DISPONIBLE = "LLM_NO_DISPONIBLE"
    DEPENDENCIA_NO_DISPONIBLE = "DEPENDENCIA_NO_DISPONIBLE"
    ERROR_INTERNO = "ERROR_INTERNO"


class FinanciaError(Exception):
    """Error con un código estable y un estado HTTP asociado."""

    codigo: CodigoError = CodigoError.ERROR_INTERNO
    status_code: int = 500
    title: str = "Error interno"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.title
        super().__init__(self.detail)


class SobreEjecucionError(FinanciaError):
    codigo = CodigoError.SOBRE_EJECUCION
    status_code = 409
    title = "Sobre-ejecución"


class FueraDeVigenciaError(FinanciaError):
    codigo = CodigoError.FUERA_DE_VIGENCIA
    status_code = 422
    title = "Fuera de vigencia"


class LimiteAdministrativoError(FinanciaError):
    codigo = CodigoError.LIMITE_ADMINISTRATIVO
    status_code = 422
    title = "Límite administrativo superado"


class SoporteInvalidoError(FinanciaError):
    codigo = CodigoError.SOPORTE_INVALIDO
    status_code = 422
    title = "Soporte inválido"


class GastoConfirmadoInmutableError(FinanciaError):
    codigo = CodigoError.GASTO_CONFIRMADO_INMUTABLE
    status_code = 409
    title = "Gasto confirmado inmutable"


class SolicitudInvalidaError(FinanciaError):
    codigo = CodigoError.SOLICITUD_INVALIDA
    status_code = 422
    title = "Solicitud inválida"


class RecursoDuplicadoError(FinanciaError):
    codigo = CodigoError.RECURSO_DUPLICADO
    status_code = 409
    title = "Recurso duplicado"


class NoEncontradoError(FinanciaError):
    codigo = CodigoError.NO_ENCONTRADO
    status_code = 404
    title = "Recurso no encontrado"


class ConflictoConcurrenciaError(FinanciaError):
    codigo = CodigoError.CONFLICTO_CONCURRENCIA
    status_code = 409
    title = "Conflicto de concurrencia"


class NoAutenticadoError(FinanciaError):
    codigo = CodigoError.NO_AUTENTICADO
    status_code = 401
    title = "No autenticado"


class SinPermisoError(FinanciaError):
    codigo = CodigoError.SIN_PERMISO
    status_code = 403
    title = "Sin permiso"


class DependenciaNoDisponibleError(FinanciaError):
    codigo = CodigoError.DEPENDENCIA_NO_DISPONIBLE
    status_code = 503
    title = "Dependencia no disponible"


class LlmNoDisponibleError(FinanciaError):
    codigo = CodigoError.LLM_NO_DISPONIBLE
    status_code = 503
    title = "Servicio de extracción no disponible"

    def __init__(self, detail: str | None = None) -> None:
        super().__init__(
            detail
            or "El proveedor LLM no respondió; registre el gasto manualmente."
        )
