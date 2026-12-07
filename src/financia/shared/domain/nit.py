"""Objeto de valor `NIT` con dígito de verificación módulo 11.

Regla de `docs/specs/sdd/domain-model.yaml`: 9 dígitos + dígito de
verificación módulo 11. La validación es propia del objeto de valor y se
comparte por el shared kernel porque tanto Donante (GestionFondos) como el
proveedor de un Gasto (EjecucionGastos) necesitan el mismo NIT.
"""

from __future__ import annotations

from dataclasses import dataclass

_PESOS = (3, 7, 13, 17, 19, 23, 29, 37, 41)


def digito_verificacion(numero: str) -> int:
    """Calcula el DV módulo 11 de los 9 dígitos del NIT.

    Se aplican los pesos 3, 7, 13, 17, 19, 23, 29, 37 y 41 de izquierda a
    derecha. El residuo menor que 2 es el DV; en otro caso es ``11 - residuo``.
    Con estos pesos el NIT de ejemplo 900.123.456 tiene DV 6.
    """

    if len(numero) != 9 or not numero.isdigit():
        raise ValueError("El NIT debe tener 9 dígitos antes del DV")
    suma = sum(
        int(digito) * peso
        for digito, peso in zip(numero, _PESOS, strict=True)
    )
    residuo = suma % 11
    return residuo if residuo < 2 else 11 - residuo


@dataclass(frozen=True, slots=True)
class NIT:
    """NIT normalizado a 10 dígitos, sin puntos ni guiones."""

    valor: str

    def __post_init__(self) -> None:
        if not isinstance(self.valor, str):
            raise ValueError("El NIT debe expresarse como texto")
        if len(self.valor) != 10 or not self.valor.isdigit():
            raise ValueError("El NIT normalizado debe tener 10 dígitos")
        numero, verificacion = self.valor[:9], int(self.valor[9])
        esperado = digito_verificacion(numero)
        if verificacion != esperado:
            raise ValueError(
                "Dígito de verificación inválido: "
                f"se esperaba {esperado} y se recibió {verificacion}"
            )

    @classmethod
    def desde(cls, texto: str) -> NIT:
        limpio = (
            texto.strip()
            .replace(".", "")
            .replace("-", "")
            .replace(" ", "")
        )
        if len(limpio) != 10 or not limpio.isdigit():
            raise ValueError("El NIT debe tener 9 dígitos más el DV")
        return cls(limpio)

    @property
    def numero(self) -> str:
        return self.valor[:9]

    @property
    def dv(self) -> int:
        return int(self.valor[9])

    def __str__(self) -> str:
        return f"{self.numero}-{self.dv}"
