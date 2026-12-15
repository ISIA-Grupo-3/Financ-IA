# Implementation Plan: Pruebas de software y evaluación del proceso asistido por IA (Entregable 3, punto 2)

**Branch**: `008-pruebas-evals-graders` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/008-pruebas-evals-graders/spec.md`

## Summary

Consolidar la verificación del prototipo del Entregable 2 en tres piezas: (1)
ampliar la suite de pruebas existente (116 pruebas) hasta ≥ 80 % de cobertura
de líneas sobre las capas `domain` y `application` de los seis bounded contexts
y la lógica de negocio de `financia_mcp`, con trazabilidad `rf()/nfr()` a los
42 escenarios Gherkin y mediciones reproducibles de NFR; (2) un Golden Dataset
versionado de ≥ 20 tareas de ingeniería en `evals/golden/` con criterios de
aceptación verificables automáticamente; (3) un pipeline de graders en
`evals/` ejecutable con un solo comando y sin claves externas, con un grader
determinista que reutiliza los verificadores existentes (ruff, mypy,
`arch-guard`, `bdd-pytest-sync --strict`, pytest, contratos OpenAPI/MCP) y un
LLM-as-a-Judge con rúbrica explícita calibrado contra revisión humana.

## Technical Context

**Language/Version**: Python 3.12 (imagen Docker `python:3.12-slim`); host con
Python 3.13/3.14 vía `uv`. Scripts de evals en Python estándar + PyYAML.

**Primary Dependencies**: existentes: pytest 8, pytest-asyncio, ruff, mypy,
PyYAML, google-genai (adaptador real del juez), pypdf. Nuevas: `pytest-cov`
(cobertura), `coverage` (reporte). Sin dependencias alucinadas: toda nueva
dependencia MUST existir en PyPI y estar fijada en `requirements-dev.txt`.

**Storage**: sistema de archivos: tareas YAML en `evals/golden/`, rúbrica YAML
en `evals/graders/`, reportes JSON/Markdown en `evals/reports/`, evidencia en
`evidence/e3/`. Sin base de datos nueva.

**Testing**: la suite ampliada vive en `tests/` (unit, integration, contract,
concurrency, resilience). Los graders se validan con artefactos de control:
uno bueno (Pass esperado) y uno malo con prueba engañosa (Fail esperado).

**Target Platform**: Linux (Docker Compose) y host con `uv`. El pipeline no
requiere contenedores: opera sobre el árbol del repositorio.

**Project Type**: infraestructura de pruebas y evaluación sobre un monolito
modular web-service existente (FastAPI + React + MCP).

**Performance Goals**: suite completa + cobertura en ≤ 5 min en host; corrida
del pipeline sobre el dataset completo en ≤ 10 min en modo simulado.

**Constraints**: un solo comando por pipeline (EV-11); operación sin
`GEMINI_API_KEY` (modo simulado determinista); ningún grader reporta Pass por
omisión (EV-07); commit bloqueado con veredicto Fail (EV-12).

**Scale/Scope**: ≥ 20 tareas doradas; 42 escenarios Gherkin; 6 bounded
contexts; ~159 módulos Python en `src/`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio / regla | Veredicto | Justificación |
| :--- | :--- | :--- |
| I. Especificación como fuente de verdad | ✅ | Los `EV-xx` son requisitos de proceso; `docs/specs/sdd/*` y la RTM no se modifican. |
| II. DDD estricto | ✅ | No se tocan agregados ni glosario. Las entidades nuevas (TareaDorado, Rubrica…) son de ingeniería, viven en `evals/`, no en el dominio. |
| III. Confirmación humana obligatoria | ✅ | El pipeline no escribe en la base del producto; el juez solo lee artefactos. La integración de artefactos Fall queda en manos del revisor humano (EV-12). |
| IV. Sobre-ejecución bloqueante | ✅ | No aplica: no hay lógica de negocio nueva. |
| V. Verificación determinista externa | ✅ | El grader determinista es externo al generador; el LLM-as-a-Judge se calibra contra revisión humana (EV-09); commit solo con 0 errores de `rtm-audit`. |
| VI. Simplicidad y trazabilidad | ✅ | Cada prueba declara `rf()/nfr()` (EV-02); mediciones NFR con scripts versionados (EV-04, hereda E2-05). |
| E2-03. Fronteras y SDK confinado | ✅ | `google-genai` solo se importa en el adaptador del juez (`evals/graders/`), fuera de `src/financia/**` (alcance de la regla B3 de `arch-guard`); el patrón replica el confinamiento del puerto `LLMProvider`. |
| E2-04. Pruebas trazables | ✅ | EV-02/EV-03 extienden la regla a toda la suite ampliada; `bdd-pytest-sync --strict` ya la verifica. |

**Violaciones**: ninguna. No hay entradas en Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/008-pruebas-evals-graders/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   ├── pipeline-cli.md  # Contrato del comando único y códigos de salida
│   ├── tarea-dorada.md  # Esquema YAML de tarea y criterios
│   ├── rubrica.md       # Esquema de la rúbrica del juez
│   └── reporte.md       # Esquema JSON del reporte de corrida
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
evals/                        # NUEVO — punto 5.2 del curso
├── golden/                   # EV-05: ≥ 20 tareas
│   ├── _schema.yaml          # Esquema de referencia de tarea dorada
│   ├── reglas/T-*.yaml       # Categoría: agregar regla de negocio
│   ├── defectos/T-*.yaml     # Categoría: corregir un defecto
│   ├── casos-borde/T-*.yaml  # Categoría: pruebas de casos borde
│   └── refactor/T-*.yaml     # Categoría: refactorizar un módulo
├── graders/
│   ├── grader_determinista.py  # EV-07: ruff, mypy, arch-guard, pytest, contratos
│   ├── llm_judge.py             # EV-08: rúbrica; adaptador gemini/simulado
│   ├── adaptador_juez.py        # Puerto del juez: real + simulado (EV-11)
│   ├── heuristica_pruebas.py    # Detección determinista de pruebas engañosas
│   ├── rubrica.yaml             # Rúbrica versionada (escala, política, umbral)
│   └── validador_dataset.py     # EV-06: criterios verificables, 4 categorías
├── calibracion/
│   ├── muestra.csv             # Veredictos humanos sobre la muestra
│   ├── calibracion_juez.py     # EV-09: matriz de acuerdo humano vs. juez
│   └── calibracion.md          # Documento de calibración versionado
├── reports/                     # EV-10: salidas de corrida (JSON + Markdown)
└── run_pipeline.py              # EV-11: comando único; EV-12: exit ≠ 0 con Fail

tests/                         # AMPLIADA hasta ≥ 80 % (EV-01)
├── unit/ … contract/ … (existentes + nuevas)
└── coverage/                   # NUEVO: config de medición y umbrales

scripts/                        # HEREDADA: mediciones NFR (EV-04)
evidence/e3/                    # NUEVO: evidencia reproducible de corridas
```

**Structure Decision**: `evals/` en la raíz porque el punto 5.2 del curso exige
carpeta `/evals` con golden dataset, scripts/rúbricas de graders y reportes.
La suite se amplía dentro del árbol `tests/` existente para heredar su
configuración de pytest (`pyproject.toml`: marcadores `rf()/nfr()`, asyncio).
Los verificadores deterministas existentes (`skills/arch-guard`,
`skills/bdd-pytest-sync`) se **invocan**, no se duplican.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

Sin violaciones: tabla vacía.
