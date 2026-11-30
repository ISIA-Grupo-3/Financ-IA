# Feature Specification: Identidad, Auditoría y exposición MCP

**Feature Branch**: `006-identidad-auditoria-mcp`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Usuarios, roles y bitácora de solo anexado que audita quién, cuándo y qué cambió (incluidas las propuestas del agente), y exposición de las 5 herramientas MCP que heredan permisos e invariantes de la API (bounded contexts Identidad y Auditoría + requisito transversal RF-12)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Auditar cada cambio (Priority: P1)

Como auditor de la ESAL quiero saber quién, cuándo y qué cambió, incluidas
las propuestas del agente, para responder ante el donante y la DIAN.

**Why this priority**: la trazabilidad es la razón de ser del producto; sin
bitácora no hay rendición creíble.

**Independent Test**: se puede probar confirmando un gasto y verificando en
la bitácora usuario, fecha y acción enlazada a la propuesta original.

**Acceptance Scenarios**:

1. **Given** el usuario "tesorero@fundacion.org", **When** confirma un gasto, **Then** la bitácora registra usuario, fecha y acción, y es de solo anexado.
2. **Given** una propuesta del agente, **When** se emite, **Then** la bitácora la registra con su confianza y sin efecto contable.

---

### User Story 2 - Operar vía MCP con los mismos permisos (Priority: P1)

Como integrador quiero que cualquier cliente MCP use las herramientas del
negocio sin poder saltarse las invariantes de la API.

**Why this priority**: el agente nunca escribe la BD; todo pasa por MCP con
los permisos del usuario. Es la decisión arquitectónica central.

**Independent Test**: se puede probar invocando registrar_gasto vía MCP con
un gasto que sobre-ejecuta y verificando el rechazo idéntico al de la API.

**Acceptance Scenarios**:

1. **Given** un cliente MCP autenticado, **When** lista herramientas, **Then** ve registrar_gasto, consultar_saldo_rubro, listar_gastos, generar_informe y buscar_normativa.
2. **Given** un gasto que sobre-ejecuta el rubro, **When** el cliente MCP invoca registrar_gasto, **Then** se rechaza con "SOBRE_EJECUCION", igual que la API.

---

### Edge Cases

- Un cliente MCP con token vencido: todas las herramientas responden 401; nada se ejecuta.
- Bitácora: los registros nunca se modifican ni borran (solo anexado).
- Aislamiento multi-tenant: cada herramienta solo ve datos de la organización autenticada (NFR-10).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (RF-13)**: El sistema MUST auditar quién, cuándo y qué cambió, incluida la propuesta del agente, en una bitácora de solo anexado.
- **FR-002 (RF-12)**: El sistema MUST exponer 5 herramientas MCP con los mismos permisos e invariantes que la API.

### Key Entities *(include if feature involves data)*

- **RegistroAuditoria**: agregado de solo anexado con UsuarioId, OrganizacionId y Accion.
- **Usuario / Organización**: identidad del tenant; shared kernel mínimo con el resto de contextos.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de las acciones de negocio (confirmaciones, anulaciones, propuestas) queda en la bitácora.
- **SC-002**: 0 fugas de datos entre organizaciones en 100 pruebas vía API y MCP (NFR-10).
- **SC-003**: Una herramienta MCP rechaza exactamente lo mismo que la API ante la misma operación inválida.

## Assumptions

- Las herramientas MCP no tienen lógica de negocio propia: llaman a la API.
- Autenticación por token del usuario; el MCP actúa en nombre de quien llama.
- OpenTelemetry instrumenta API, agente y MCP para trazas y latencias.
