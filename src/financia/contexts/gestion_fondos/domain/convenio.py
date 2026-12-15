"""Agregado `Convenio` (GestionFondos).

Invariantes de `docs/specs/sdd/domain-model.yaml`:

- **INV-CON-01**: la suma de los topes de los rubros es menor o igual al monto
  del convenio.
- **INV-CON-02**: lo ejecutado por rubro es menor o igual al tope del rubro;
  toda sobre-ejecución se rechaza con `SOBRE_EJECUCION`.
- **INV-CON-03**: no se ejecuta un gasto cuya fecha del soporte esté fuera de la
  vigencia del convenio (`FUERA_DE_VIGENCIA`).
- **INV-CON-04**: los gastos administrativos no superan el porcentaje pactado
  del monto del convenio (10 % por defecto, `LIMITE_ADMINISTRATIVO`).

El agregado lleva `version` para el bloqueo optimista de AD-06; la versión la
incrementa el repositorio al persistir, no una regla de negocio.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

from financia.contexts.gestion_fondos.domain.dinero import Dinero
from financia.contexts.gestion_fondos.domain.periodo_vigencia import (
    PeriodoVigencia,
)
from financia.contexts.gestion_fondos.domain.rubro import Rubro
from financia.shared.domain.errors import (
    FueraDeVigenciaError,
    LimiteAdministrativoError,
)

_PORCENTAJE_POR_DEFECTO = Decimal("0.1000")
_CUATRO_DECIMALES = Decimal("0.0001")


@dataclass(slots=True)
class Convenio:
    """Acuerdo con un Donante que fija monto, vigencia, rubros y condiciones."""

    id: UUID
    organizacion_id: UUID
    donante_id: UUID
    nombre: str
    monto: Dinero
    vigencia: PeriodoVigencia
    creado_por: UUID
    porcentaje_administrativo: Decimal = _PORCENTAJE_POR_DEFECTO
    ejecutado_administrativo: Dinero = field(default_factory=Dinero.cero)
    version: int = 0
    rubros: list[Rubro] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.nombre.strip():
            raise ValueError("El nombre del Convenio no puede estar vacío")
        self.rubros = list(self.rubros)
        self.porcentaje_administrativo = self._normalizar_porcentaje(
            self.porcentaje_administrativo
        )
        if self.version < 0:
            raise ValueError("La versión del Convenio no puede ser negativa")
        if self.ejecutado_administrativo > self.limite_administrativo:
            raise LimiteAdministrativoError(
                "Lo ejecutado administrativo supera el porcentaje pactado"
            )
        self._validar_suma_topes()
        self._validar_codigos_unicos()

    @staticmethod
    def _normalizar_porcentaje(valor: Decimal | int | str) -> Decimal:
        try:
            porcentaje = Decimal(str(valor))
        except Exception as exc:  # noqa: BLE001 - se traduce a error de dominio
            raise ValueError("Porcentaje administrativo inválido") from exc
        if porcentaje < 0 or porcentaje > 1:
            raise ValueError("El porcentaje administrativo debe estar entre 0 y 1")
        exponente = porcentaje.as_tuple().exponent
        if not isinstance(exponente, int) or exponente < -4:
            raise ValueError(
                "El porcentaje administrativo admite hasta cuatro decimales"
            )
        return porcentaje.quantize(_CUATRO_DECIMALES, rounding=ROUND_HALF_UP)

    @property
    def limite_administrativo(self) -> Dinero:
        """Monto máximo de gastos administrativos (INV-CON-04)."""

        return self.monto.multiplicar_por(self.porcentaje_administrativo)

    def _validar_suma_topes(self) -> None:
        """INV-CON-01: suma de topes ≤ monto del Convenio."""

        suma = Dinero.cero()
        for rubro in self.rubros:
            if rubro.convenio_id != self.id:
                raise ValueError("El Rubro pertenece a otro Convenio")
            suma = suma.sumar(rubro.tope)
        if suma > self.monto:
            raise ValueError(
                f"La suma de topes ({suma}) supera el monto del Convenio "
                f"({self.monto})"
            )

    def _validar_codigos_unicos(self) -> None:
        codigos = [rubro.codigo for rubro in self.rubros]
        if len(codigos) != len(set(codigos)):
            raise ValueError("Los códigos de Rubro deben ser únicos en el Convenio")

    def agregar_rubro(self, rubro: Rubro) -> None:
        """Añade un Rubro validando INV-CON-01 y la unicidad de código."""

        if rubro.convenio_id != self.id:
            raise ValueError("El Rubro pertenece a otro Convenio")
        if any(existente.codigo == rubro.codigo for existente in self.rubros):
            raise ValueError(f"Ya existe el Rubro {rubro.codigo}")
        suma = sum((r.tope for r in self.rubros), Dinero.cero()).sumar(rubro.tope)
        if suma > self.monto:
            raise ValueError(
                f"La suma de topes ({suma}) supera el monto del Convenio "
                f"({self.monto})"
            )
        self.rubros.append(rubro)

    def obtener_rubro(self, codigo: str) -> Rubro:
        for rubro in self.rubros:
            if rubro.codigo == codigo:
                return rubro
        raise ValueError(f"No existe el Rubro {codigo} en el Convenio")

    def validar_fecha_soporte(self, fecha_soporte: date) -> None:
        """INV-CON-03: la fecha del Soporte debe estar dentro de la vigencia."""

        if type(fecha_soporte) is not date:
            raise ValueError("La fecha del Soporte debe ser una fecha de negocio")
        if not self.vigencia.contiene(fecha_soporte):
            raise FueraDeVigenciaError(
                f"La fecha {fecha_soporte.isoformat()} está fuera de la vigencia "
                f"{self.vigencia.inicio.isoformat()}–{self.vigencia.fin.isoformat()}"
            )

    def registrar_ejecucion(
        self,
        rubro: Rubro | str,
        valor: Dinero,
        fecha_soporte: date,
        *,
        es_administrativo: bool = False,
    ) -> None:
        """Registra la ejecución de un Gasto contra un Rubro.

        Valida INV-CON-03 (vigencia), INV-CON-02 (tope del Rubro) e INV-CON-04
        (límite administrativo). La firma incluye la fecha del Soporte porque
        sin ella no es posible realizar INV-CON-03; el caso de uso la obtiene
        del Gasto confirmado.
        """

        importe = valor if isinstance(valor, Dinero) else Dinero.desde(valor)
        self.validar_fecha_soporte(fecha_soporte)
        rubro_objetivo = (
            rubro if isinstance(rubro, Rubro) else self.obtener_rubro(rubro)
        )
        rubro_objetivo.validar_ejecucion(importe)

        if es_administrativo:
            nuevo_administrativo = self.ejecutado_administrativo.sumar(importe)
            if nuevo_administrativo > self.limite_administrativo:
                raise LimiteAdministrativoError(
                    f"El gasto administrativo deja "
                    f"{nuevo_administrativo} sobre un límite de "
                    f"{self.limite_administrativo} "
                    f"({self.porcentaje_administrativo:%} del monto)"
                )

        rubro_objetivo.registrar_ejecucion(importe)
        if es_administrativo:
            self.ejecutado_administrativo = self.ejecutado_administrativo.sumar(
                importe
            )

    def liberar_ejecucion(
        self,
        rubro: Rubro | str,
        valor: Dinero,
        *,
        es_administrativo: bool = False,
    ) -> None:
        """Libera saldo por la anulación de un Gasto confirmado (INV-GAS-02)."""

        importe = valor if isinstance(valor, Dinero) else Dinero.desde(valor)
        rubro_objetivo = (
            rubro if isinstance(rubro, Rubro) else self.obtener_rubro(rubro)
        )
        rubro_objetivo.liberar(importe)
        if es_administrativo:
            self.ejecutado_administrativo = self.ejecutado_administrativo.restar(
                importe
            )

    def __str__(self) -> str:
        return f"Convenio({self.nombre}, {self.monto} {Dinero.MONEDA})"
