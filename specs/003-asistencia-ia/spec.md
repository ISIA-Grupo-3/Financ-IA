# Feature Specification: Asistencia IA (extracción y propuesta de imputación)

**Feature Branch**: `003-asistencia-ia`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Convertir un soporte cargado en una propuesta de gasto: extraer proveedor, NIT, fecha, valor e ítems con confianza por campo, y proponer convenio y rubro con saldo resultante, sin confirmar nunca (bounded context Asistencia IA, supporting)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Extraer campos del soporte (Priority: P1)

Como tesorero quiero que el asistente lea la factura y extraiga los datos
para no teclearlos a mano.

**Why this priority**: la extracción es el ahorro de tiempo principal de la
asistencia; sin ella no hay propuesta.

**Independent Test**: se puede probar procesando una factura legible y
verificando que la propuesta contiene los cinco campos con confianza entre
0 y 1.

**Acceptance Scenarios**:

1. **Given** un soporte PDF legible, **When** el asistente lo procesa, **Then** la propuesta contiene proveedor, NIT, fecha, valor e ítems con confianza por campo.
2. **Given** un soporte con fecha ilegible, **When** el asistente lo procesa, **Then** el campo fecha queda marcado para revisión humana por baja confianza.

---

### User Story 2 - Proponer imputación sin confirmar (Priority: P1)

Como tesorero quiero que el asistente sugiera convenio y rubro con el saldo
resultante, pero que nada se ejecute sin mi confirmación.

**Why this priority**: la propuesta es la colaboración humano-IA central;
el "sin confirmar" es la salvaguarda de confianza.

**Independent Test**: se puede probar verificando que tras una propuesta el
saldo del rubro no cambia hasta la confirmación.

**Acceptance Scenarios**:

1. **Given** una extracción por $500.000 y un rubro "MAT" con saldo $6.000.000, **When** el asistente propone, **Then** la propuesta muestra convenio, rubro, saldo resultante ($5.500.000) y confianza.
2. **Given** una propuesta emitida sin confirmar, **When** se consulta el saldo, **Then** el saldo sigue en $6.000.000 y la propuesta queda en la bitácora sin efecto contable.

---

### Edge Cases

- El proveedor LLM falla: el flujo degrada a registro manual (NFR-06); la propuesta nunca es obligatoria.
- La propuesta es inmutable una vez emitida; corregir es emitir otra propuesta.
- Un soporte con múltiples ítems: la extracción lista todos; la imputación es una sola por gasto.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (RF-04)**: El sistema MUST extraer proveedor, NIT, fecha, valor e ítems con confianza por campo, guardando modelo y versión del prompt.
- **FR-002 (RF-05)**: El sistema MUST proponer convenio y rubro con saldo resultante, sin efecto hasta confirmación humana.

### Key Entities *(include if feature involves data)*

- **PropuestaExtraccion**: agregado inmutable con los campos extraídos y su confianza.
- **CampoExtraido / Confianza**: objetos de valor; confianza en [0, 1].

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Al menos 90 % de los campos se extraen correctamente, y 95 % en NIT y valor (NFR-08).
- **SC-002**: El 100 % de las propuestas quedan sin efecto contable hasta confirmación humana.
- **SC-003**: La extracción de un soporte de hasta 10 MB completa en P95 ≤ 12.000 ms (NFR-03).

## Assumptions

- El proveedor LLM es externo y multimodal, detrás de un adaptador (capa anticorrupción) que permite cambiarlo.
- El contexto nunca confirma: la confirmación ocurre en Ejecución de Gastos (spec 002).
- Los umbrales de confianza son configurables; el marcado para revisión inicia en 0,80.
