# Feature Specification: Ejecución de Gastos

**Feature Branch**: `002-ejecucion-gastos`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Cargar soportes, crear gastos propuestos, imputarlos a convenio y rubro, confirmarlos con confirmación humana, rechazar sobre-ejecución y gastos fuera de vigencia, y anular gastos confirmados (bounded context Ejecución de Gastos)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cargar soporte y crear gasto propuesto (Priority: P1)

Como tesorero quiero subir la factura del gasto para que quede respaldado y
arranque el flujo de registro.

**Why this priority**: todo gasto nace de un soporte; sin carga no hay flujo.

**Independent Test**: se puede probar subiendo un PDF de 2 MB y verificando
que se crea un gasto "Propuesto" sin afectar saldo.

**Acceptance Scenarios**:

1. **Given** un usuario autenticado, **When** carga "factura-materiales.pdf" (2 MB), **Then** el soporte queda almacenado con hash y se crea un gasto "Propuesto".
2. **Given** un archivo de 15 MB o formato no permitido, **When** se intenta cargar, **Then** se rechaza con error "SOPORTE_INVALIDO".

---

### User Story 2 - Confirmar gasto con imputación (Priority: P1)

Como tesorero quiero aceptar (o corregir) la imputación propuesta y
confirmar el gasto para que se descuente del rubro.

**Why this priority**: la confirmación es el acto que ejecuta el
presupuesto; es el corazón del control.

**Independent Test**: se puede probar confirmando un gasto de $500.000 con
saldo $6.000.000 y verificando el nuevo saldo de $5.500.000.

**Acceptance Scenarios**:

1. **Given** un gasto "Propuesto" con propuesta de imputación al rubro "MAT", **When** el usuario la acepta y confirma, **Then** el gasto pasa a "Confirmado" y el saldo baja en el valor del gasto.
2. **Given** una propuesta con imputación incorrecta, **When** el usuario la corrige al rubro "TRA" y confirma, **Then** el gasto queda imputado al rubro corregido.

---

### User Story 3 - Rechazar sobre-ejecución y fuera de vigencia (Priority: P1)

Como donante quiero la certeza de que ningún gasto deja el saldo en negativo
o se ejecuta fuera de la vigencia del convenio.

**Why this priority**: es la invariante que sostiene la confianza del
donante y la permanencia en el RTE.

**Independent Test**: se puede probar confirmando un gasto de $2.500.000
contra un saldo de $2.100.000 y verificando el rechazo "SOBRE_EJECUCION".

**Acceptance Scenarios**:

1. **Given** un gasto por $2.500.000 contra saldo $2.100.000, **When** se confirma, **Then** se rechaza con "SOBRE_EJECUCION" y el gasto sigue "Propuesto".
2. **Given** un soporte con fecha fuera de la vigencia, **When** se confirma, **Then** se rechaza con "FUERA_DE_VIGENCIA".

---

### User Story 4 - Anular gasto confirmado (Priority: P3)

Como tesorero quiero anular con motivo un gasto confirmado erróneo para
liberar el saldo sin borrar la trazabilidad.

**Why this priority**: es la única vía de reversión; no bloquea el flujo
principal.

**Independent Test**: se puede probar anulando un gasto confirmado y
verificando que el saldo vuelve a su valor previo.

**Acceptance Scenarios**:

1. **Given** un gasto "Confirmado", **When** se anula con motivo, **Then** pasa a "Anulado" y el saldo se libera.
2. **Given** un gasto "Confirmado", **When** se intenta editar su valor, **Then** se rechaza con "GASTO_CONFIRMADO_INMUTABLE".

---

### Edge Cases

- 50 confirmaciones simultáneas sobre el mismo rubro: ninguna combinación puede dejar el saldo negativo (NFR-11).
- El gasto usa la fecha del soporte, no la fecha de registro (decisión de ambigüedad resuelta).
- Un gasto administrativo se rige además por el límite del convenio (RF-15).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (RF-03)**: El sistema MUST aceptar soportes PDF/JPG/PNG de hasta 10 MB y crear un gasto "Propuesto".
- **FR-002 (RF-06)**: El sistema MUST permitir aceptar o corregir la imputación y confirmar el gasto con confirmación humana.
- **FR-003 (RF-07)**: El sistema MUST rechazar sobre-ejecuciones ("SOBRE_EJECUCION") y gastos fuera de vigencia ("FUERA_DE_VIGENCIA").
- **FR-004 (RF-14)**: El sistema MUST permitir anular gastos confirmados con motivo, liberando saldo, sin permitir su edición.
- **FR-005 (RF-15)**: El sistema MUST rechazar gastos administrativos que superen el porcentaje pactado ("LIMITE_ADMINISTRATIVO").

### Key Entities *(include if feature involves data)*

- **Gasto**: salida de recursos con soporte, imputación y estado (Propuesto/Confirmado/Anulado).
- **DocumentoSoporte**: objeto de valor que referencia el archivo almacenado y su hash.
- **Imputacion**: objeto de valor con convenioId y código de rubro.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de las confirmaciones que sobre-ejecutarían un rubro son rechazadas, incluso bajo concurrencia.
- **SC-002**: Un gasto se registra de soporte a confirmación en menos de 3 minutos.
- **SC-003**: La anulación de un gasto devuelve el saldo exacto en menos de 1 minuto.

## Assumptions

- La confirmación del gasto y el registro de ejecución en el convenio ocurren en la misma transacción con bloqueo optimista.
- La fecha del gasto es la fecha del soporte.
- La propuesta de imputación la genera la Asistencia IA (spec 003); este contexto solo confirma.
