# Feature Specification: Gestión de Fondos

**Feature Branch**: `001-gestion-fondos`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Registrar donantes y convenios con rubros y topes que no superen el monto del convenio, con saldo disponible por rubro (bounded context Gestión de Fondos, core de FinancIA)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Registrar donante (Priority: P1)

Como tesorero de una ESAL quiero registrar al donante con su NIT para
imputarle después los convenios y gastos.

**Why this priority**: sin donantes no existen convenios; es el primer paso
de cualquier flujo del sistema.

**Independent Test**: se puede probar registrando un donante con NIT válido
y verificando que queda activo y visible solo en mi organización.

**Acceptance Scenarios**:

1. **Given** un usuario autenticado de la organización, **When** registra un donante con NIT "900123456-3", **Then** el donante queda activo y solo visible en su organización.
2. **Given** un NIT con dígito de verificación incorrecto, **When** se intenta registrar, **Then** se rechaza con error "NIT_INVALIDO".
3. **Given** un donante ya registrado con ese NIT en la organización, **When** se intenta registrar otro con el mismo NIT, **Then** se rechaza con error "NIT_DUPLICADO".

---

### User Story 2 - Registrar convenio con rubros y topes (Priority: P1)

Como coordinador de la ESAL quiero pactar con el donante un convenio con
monto, vigencia, rubros y topes para crear el fondo restringido.

**Why this priority**: el convenio es el contrato que gobierna toda la
ejecución; sin él no hay saldo que controlar.

**Independent Test**: se puede probar registrando un convenio por
$10.000.000 con rubros cuyos topes sumen exactamente el monto.

**Acceptance Scenarios**:

1. **Given** un donante registrado, **When** se crea un convenio por $10.000.000 con rubros "MAT" ($6.000.000) y "TRA" ($4.000.000), **Then** el convenio queda registrado y el saldo disponible de cada rubro es igual a su tope.
2. **Given** un convenio propuesto cuyos topes suman más que el monto, **When** se intenta registrar, **Then** se rechaza con error "TOPES_EXCEDEN_MONTO".

---

### User Story 3 - Limitar gastos administrativos (Priority: P3)

Como coordinador quiero que el convenio limite los gastos administrativos a
un porcentaje de su monto para cumplir las condiciones del donante.

**Why this priority**: es una regla de negocio acordada a mitad del
proyecto (RF-15); no bloquea el flujo principal.

**Independent Test**: se puede probar confirmando gastos administrativos
hasta el 10 % del monto y verificando que el siguiente se rechaza.

**Acceptance Scenarios**:

1. **Given** un convenio con límite administrativo del 10 %, **When** los gastos administrativos confirmados alcanzarían $1.000.000, **Then** el siguiente gasto administrativo se rechaza con error "LIMITE_ADMINISTRATIVO".

---

### Edge Cases

- ¿Qué pasa si el convenio se registra con vigencia ya vencida? No se puede ejecutar ningún gasto (invariante INV-CON-03).
- ¿Qué pasa si dos usuarios registran el mismo NIT a la vez? Solo una transacción gana; la otra recibe "NIT_DUPLICADO".

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (RF-01)**: El sistema MUST registrar donantes con NIT válido (módulo 11) y único por organización.
- **FR-002 (RF-02)**: El sistema MUST registrar convenios cuya suma de topes no supere el monto del convenio.
- **FR-003 (RF-15)**: El sistema MUST limitar los gastos administrativos al porcentaje pactado (10 % por defecto).

### Key Entities *(include if feature involves data)*

- **Donante**: persona u organización que entrega recursos; identificado por NIT único por organización.
- **Convenio**: acuerdo con monto, vigencia y rubros; agrega los rubros con sus topes y el contador de ejecutado por rubro.
- **Rubro**: línea presupuestal del convenio con un tope (entidad interna del agregado Convenio).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un tesorero registra un donante y un convenio completo en menos de 5 minutos.
- **SC-002**: El 100 % de los convenios registrados cumple la invariante de topes (suma ≤ monto).
- **SC-003**: El saldo disponible por rubro es consultable en menos de 300 ms al P95.

## Assumptions

- Moneda COP y organización como tenant aislado (SUP-02).
- La vigencia del convenio se expresa como periodo con inicio ≤ fin.
- Los convenios no se editan una vez tienen ejecución; se anulan y se crean de nuevo.
