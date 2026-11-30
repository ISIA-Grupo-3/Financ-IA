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

## Development Workflow

1. Cambio de negocio → Skill `ddd-bdd-impact` lista lo afectado.
2. El equipo (o la IA) propone el diff → revisión humana.
3. Skill `rtm-audit` audita (A1–A9) y regenera la RTM con `--write`.
4. Commit solo con 0 errores.

## Governance

- La constitución prima sobre cualquier práctica ad-hoc.
- Toda modificación de invariantes, requisitos o umbrales requiere evidencia en `evidence/`.
- Las mutaciones de regresión (M1–M6) se ejecutan sobre una copia del repositorio, nunca sobre `docs/specs`.

**Version**: 1.0.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-11-30
