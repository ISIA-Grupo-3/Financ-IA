# FinancIA Constitution

## Core Principles

### I. Especificación como fuente de verdad (NON-NEGOTIABLE)
La fuente de verdad del proyecto son los archivos versionados `docs/specs/sdd/domain-model.yaml` y `docs/specs/sdd/requirements.yaml`. Todo artefacto derivado (escenarios Gherkin, RTM, informes) se genera desde ellos; la RTM nunca se edita a mano. Ningún requisito, agregado o término existe si no está en esos archivos.

### II. DDD estricto
Cada requisito declara su bounded context y sus agregados; cada escenario Gherkin se etiqueta con `@RF-xx/@NFR-xx`, `@agg:X` y `@bc:Y`. Solo se usa el lenguaje ubicuo del glosario de `domain-model.yaml`. Las invariantes de agregados son reglas de negocio explícitas e identificadas (INV-xxx).

### III. Confirmación humana obligatoria (NON-NEGOTIABLE)
Toda propuesta generada por IA (extracción, imputación) es solo una sugerencia: no tiene efecto hasta que un humano la confirma. El agente nunca escribe en la base de datos; toda acción de negocio pasa por una herramienta MCP que llama a la API y hereda sus permisos e invariantes.

### IV. Sobre-ejecución es error bloqueante
Un gasto que deja el saldo de un rubro por debajo de cero se rechaza con el error `SOBRE_EJECUCION`; nunca es una advertencia. Lo mismo aplica a gastos fuera de vigencia y a gastos administrativos que superan el porcentaje pactado.

### V. Verificación determinista externa
Toda salida de IA se valida con un script determinista que no sea el propio modelo que generó el contenido. El commit solo se hace con 0 errores de auditoría (reglas A1–A9 de la Skill `rtm-audit`).

### VI. Simplicidad y trazabilidad
Cada número de un NFR debe estar justificado por un supuesto (SUP-xx) y verificado en al menos un escenario. Los umbrales de latencia siempre se expresan con P95 y P99. Cada cambio de alcance se propaga con la Skill `ddd-bdd-impact` y se audita antes de hacer commit.

## Supuestos del negocio

- **SUP-01**: Piloto de 50 ESAL con hasta 5 usuarios cada una, pico de 20 RPS en la API y 2 RPS en el asistente.
- **SUP-02**: Soportes PDF/JPG/PNG de hasta 10 MB, moneda COP.
- **SUP-03**: Las respuestas normativas son orientativas; nunca constituyen concepto jurídico.

## Reglas del Entregable 2 (v1.1.0)

Las cinco reglas siguientes aplican a todo artefacto de realización del
Entregable 2. Complementan los seis principios anteriores y no los sustituyen
ni los renumeran.

### E2-01. Generación asistida con revisión humana y evidencia

El 100 % del código y de las configuraciones del Entregable 2 MUST ser
generado con IA y revisado por una persona antes de integrarse. Cada revisión
MUST dejar evidencia versionada en `evidence/e2/`, indicando qué se generó,
qué se revisó, quién lo revisó y el resultado de la verificación.

### E2-02. Contratos primero

Ningún endpoint, evento ni herramienta MCP MUST implementarse sin un contrato
previo versionado en `specs/007-prototipo-financia/contracts/`. El contrato
MUST declarar entradas, salidas, errores y permisos. La implementación MUST
respetar el contrato; todo cambio de contrato MUST preceder al cambio de
código.

### E2-03. Fronteras entre contextos y acceso solo por MCP

Ningún bounded context MUST importar `domain` ni `application` de otro bounded
context. La comunicación entre contextos MUST hacerse por puertos, contratos
publicados o eventos. El agente de IA MUST acceder al negocio únicamente a
través del servidor MCP y MUST NOT escribir directamente en la base de datos.

### E2-04. Pruebas trazables y cobertura de escenarios Must

Toda prueba automatizada MUST declarar en su nombre o metadatos el RF o NFR
que verifica. Todo escenario Gherkin cuyo requisito tenga prioridad `Must`
MUST tener al menos una prueba automatizada asociada. Una prueba sin
trazabilidad o un escenario `Must` sin prueba MUST bloquear el commit.

### E2-05. Medición reproducible de NFR

Todo umbral de NFR MUST medirse con un script versionado en `scripts/`. El
resultado real de la medición MUST guardarse en `evidence/e2/` con fecha,
comando ejecutado y salida. Un NFR sin medición reproducible MUST NOT
declararse cumplido.

## Development Workflow

1. Cambio de negocio → Skill `ddd-bdd-impact` lista lo afectado.
2. El equipo (o la IA) propone el diff → revisión humana.
3. Skill `rtm-audit` audita (A1–A9) y regenera la RTM con `--write`.
4. Commit solo con 0 errores.

## Governance

- La constitución prima sobre cualquier práctica ad-hoc.
- Toda modificación de invariantes, requisitos o umbrales requiere evidencia en `evidence/`.
- Las mutaciones de regresión (M1–M6) se ejecutan sobre una copia del repositorio, nunca sobre `docs/specs`.

**Version**: 1.1.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-12-06
