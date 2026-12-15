"""Candidato de la tarea T-rn-01: regla de tope de Rubro no cero.

Regla de negocio (RF-02, INV-CON-01): un Rubro con tope COP 0,00 se rechaza.
"""


class TopeInvalidoError(ValueError):
    """El tope del Rubro debe ser positivo."""


def validar_tope_rubro(tope: str) -> None:
    """Rechaza un tope de COP 0,00; acepta cualquier valor positivo.

    ``tope`` llega como texto con dos decimales (formato Dinero del dominio).
    """

    from decimal import Decimal

    valor = Decimal(tope)
    if valor <= 0:
        raise TopeInvalidoError(
            "El tope del Rubro debe ser mayor que COP 0,00"
        )
