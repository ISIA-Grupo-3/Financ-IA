# Feature Specification: Rendición de Cuentas

**Feature Branch**: `005-rendicion-cuentas`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Generar el informe de ejecución por convenio y fecha de corte en PDF, con gastos, soportes, totales y saldos, para rendir cuentas al donante (bounded context Rendición de Cuentas, supporting)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generar informe de ejecución (Priority: P1)

Como coordinador quiero generar con un clic el informe de ejecución del
convenio para enviarlo al donante al cierre.

**Why this priority**: es el artefacto que el donante exige; hoy se arma a
mano y es el mayor dolor operativo.

**Independent Test**: se puede probar generando el informe de un convenio
con 12 gastos confirmados y verificando totales y saldos a la fecha de
corte.

**Acceptance Scenarios**:

1. **Given** el convenio "CON-2026-01" con 12 gastos confirmados y 1 anulado, **When** se genera el informe con corte al 30 de junio de 2026, **Then** el PDF lista los gastos confirmados con soportes, el total es la suma de las líneas y muestra los saldos por rubro.

---

### User Story 2 - Informe emitido inmutable (Priority: P2)

Como donante quiero que el informe que me entregaron no cambie después,
aunque sigan registrándose gastos.

**Why this priority**: la inmutabilidad es lo que hace al informe auditable;
sin ella no hay confianza.

**Independent Test**: se puede probar confirmando un gasto posterior al
corte y verificando que el informe emitido no cambia.

**Acceptance Scenarios**:

1. **Given** un informe emitido con corte al 30 de junio, **When** se confirma un gasto el 15 de julio, **Then** el informe emitido no cambia y el gasto solo aparece en informes con corte posterior.

---

### Edge Cases

- Gastos anulados: se excluyen del total pero pueden listarse como anotación.
- Convenio sin gastos: el informe se emite con totales en cero.
- Fecha de corte anterior a gastos ya confirmados: esos gastos no aparecen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (RF-11)**: El sistema MUST generar el informe de ejecución por convenio y fecha de corte en PDF, con gastos, soportes, totales y saldos.
- **FR-002 (RF-11)**: El sistema MUST garantizar que un informe Emitido es inmutable y su total es la suma de sus líneas.

### Key Entities *(include if feature involves data)*

- **InformeEjecucion**: agregado con fecha de corte y líneas; inmutable una vez emitido.
- **LineaInforme**: entidad interna; una por gasto confirmado a la fecha de corte.
- **FechaCorte**: objeto de valor que define qué gastos entran.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un coordinador genera el informe completo de un convenio en menos de 2 minutos.
- **SC-002**: El 100 % de los informes emitidos permanece inmutable ante gastos posteriores.
- **SC-003**: El total del informe coincide siempre con la suma de sus líneas.

## Assumptions

- El contexto es conformista: lee el modelo de Gestión de Fondos y Ejecución de Gastos, no tiene modelo propio de gastos.
- El informe se expone también vía la herramienta MCP generar_informe.
- Formato de salida PDF; el donante define estructura final del documento.
