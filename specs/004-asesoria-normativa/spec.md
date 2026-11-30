# Feature Specification: Asesoría Normativa (RAG con citas)

**Feature Branch**: `004-asesoria-normativa`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Responder consultas normativas sobre el Régimen Tributario Especial con RAG sobre un corpus curado y versionado, con citas verificables por fragmento y estado SinFundamento cuando nada supera el umbral de relevancia (bounded context Asesoría Normativa, supporting)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Consultar la norma con citas (Priority: P1)

Como representante legal quiero preguntar al asistente sobre obligaciones
del RTE y recibir la norma con el artículo exacto.

**Why this priority**: responde la obligación recurrente que sostiene la
permanencia en el RTE; es el valor diferencial frente a contables genéricos.

**Independent Test**: se puede probar preguntando por la actualización del
registro web y verificando que la respuesta cita el artículo 364-5 E.T.

**Acceptance Scenarios**:

1. **Given** el corpus con el Estatuto Tributario, **When** pregunto "¿Cuándo debo actualizar el registro web?", **Then** la respuesta es "Fundamentada" y cita el artículo 364-5 E.T.
2. **Given** cualquier respuesta "Fundamentada", **When** se inspecciona, **Then** contiene al menos una cita con documento, artículo y fragmento.

---

### User Story 2 - Decir "Sin fundamento" cuando no hay base (Priority: P1)

Como representante legal prefiero un "no sé fundamentado" antes que una
respuesta inventada.

**Why this priority**: una respuesta sin base normativa es el peor defecto
posible en asesoría; el estado SinFundamento es la salvaguarda.

**Independent Test**: se puede probar preguntando por el ICA de Cartagena
(fuera del corpus) y verificando la respuesta "SinFundamento" sin
conclusión normativa.

**Acceptance Scenarios**:

1. **Given** una pregunta que ningún fragmento cubre con relevancia ≥ 0,75, **When** se responde, **Then** el estado es "SinFundamento" y no hay conclusión normativa.

---

### User Story 3 - Versionar el corpus (Priority: P3)

Como auditor quiero que las citas conserven la versión del corpus con la
que se emitieron, aunque el corpus cambie.

**Why this priority**: da auditabilidad histórica; no bloquea el flujo
principal.

**Independent Test**: se puede probar actualizando el corpus y verificando
que una cita vieja sigue referenciando su versión original.

**Acceptance Scenarios**:

1. **Given** una cita contra la versión 2026.1, **When** el corpus pasa a 2026.2, **Then** la cita vieja sigue en 2026.1 y las nuevas citas usan 2026.2.

---

### Edge Cases

- Pregunta dentro del corpus pero con fragmentos ambiguos: si ninguno supera 0,75, la respuesta es SinFundamento.
- La asesoría es orientativa (SUP-03): el sistema nunca emite concepto jurídico; siempre muestra las citas.
- Fragmento duplicado en dos documentos: la cita señala documento y artículo exactos.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 (RF-08)**: El sistema MUST responder consultas normativas con RAG y citas verificables por fragmento.
- **FR-002 (RF-09)**: El sistema MUST responder "SinFundamento" cuando ningún fragmento supera el umbral de relevancia (0,75), sin conclusión normativa.
- **FR-003 (RF-10)**: El sistema MUST versionar el corpus; las citas conservan su versión.

### Key Entities *(include if feature involves data)*

- **ConsultaNormativa**: agregado con la pregunta, la respuesta y su estado (Fundamentada/SinFundamento).
- **DocumentoFuente**: documento del corpus con versiones; agrega fragmentos.
- **Cita**: objeto de valor con documento, versión, artículo, fragmento y puntaje.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Al menos 85 % de las preguntas de referencia se responden correctas y con cita (NFR-09).
- **SC-002**: El 100 % de las respuestas "Fundamentadas" tienen al menos una cita.
- **SC-003**: Al menos 90 % de las preguntas fuera del corpus reciben "SinFundamento" (NFR-09).

## Assumptions

- Corpus curado y versionado: Estatuto Tributario, DUR 1625 de 2016, guías DIAN y convenios de ejemplo.
- Umbral de relevancia fijo en 0,75, definido en el escenario de RF-09.
- Las respuestas son orientativas (SUP-03) y se sirven vía la herramienta MCP buscar_normativa.
