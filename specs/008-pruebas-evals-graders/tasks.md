# Tasks: Pruebas de software y evaluación del proceso asistido por IA (Entregable 3, punto 2)

**Input**: Design documents from `/specs/008-pruebas-evals-graders/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Este feature ES una suite de pruebas y un pipeline de evaluación: las tareas de verificación están integradas en cada historia (criterio "Independent Test" del spec).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Repositorio único: `src/`, `tests/`, `evals/`, `evidence/`, `scripts/`, `skills/` en la raíz.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Estructura de `evals/` y herramienta de cobertura.

- [ ] T001 Crear la estructura de `evals/` según plan.md: `evals/golden/{reglas,defectos,casos-borde,refactor}/`, `evals/graders/`, `evals/calibracion/`, `evals/reports/` y `evals/golden/_schema.yaml` (esquema de referencia de `data-model.md` §TareaDorado).
- [ ] T002 Agregar `pytest-cov>=5,<8` y `coverage>=7,<8` a `requirements-dev.txt`; crear `tests/coverage/.coveragerc` con `source` limitado a `src/financia/contexts/*/domain`, `src/financia/contexts/*/application` y `src/financia_mcp` (excluye `__main__`), `fail_under = 80` (EV-01; `data-model.md` §ReporteEvals.cobertura).
- [ ] T003 [P] Crear `evidence/e3/` con `README.md` que documente el convenio de evidencia del Entregable 3 (fecha, comando, salida por corrida; hereda E2-05).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Línea base de cobertura y verificación de trazabilidad antes de tocar cualquier historia.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T004 Ejecutar la suite existente (`python -m pytest -q`) y medir la cobertura por paquete con la config de T002; guardar la línea base en `evidence/e3/cobertura-baseline.md` con los paquetes por debajo del 80 % (insumo de US1).
- [ ] T005 Ejecutar `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --json` y guardar el reporte de emparejamiento escenario↔prueba en `evidence/e3/`; identificar escenarios `Must` sin prueba y pruebas sin marcador `rf()/nfr()` válido (insumo de EV-02/EV-03).

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel.

---

## Phase 3: User Story 1 - Suite de pruebas automatizadas con ≥ 80 % de cobertura (Priority: P1) 🎯 MVP

**Goal**: Suite ampliada con cobertura ≥ 80 % sobre domain+application+MCP, trazabilidad completa y mediciones NFR reproducibles.

**Independent Test**: `python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc --cov-fail-under=80` exit 0 y `bdd_pytest_sync --strict` exit 0.

### Implementation for User Story 1

- [ ] T006 [P] [US1] Cerrar brechas de cobertura de `src/financia/contexts/gestion_fondos/{domain,application}` con pruebas unitarias en `tests/unit/` (marcadores `rf()/nfr()` válidos según `data-model.md` §CriterioAceptacion.verificacion; base: T004).
- [ ] T007 [P] [US1] Cerrar brechas de cobertura de `src/financia/contexts/ejecucion_gastos/{domain,application}` con pruebas unitarias en `tests/unit/` (mismo convenio; base: T004).
- [ ] T008 [P] [US1] Cerrar brechas de cobertura de `src/financia/contexts/asistencia_ia/{domain,application}` con pruebas unitarias en `tests/unit/` (mismo convenio; base: T004).
- [ ] T009 [P] [US1] Cerrar brechas de cobertura de `src/financia/contexts/asesoria_normativa/{domain,application}` con pruebas unitarias en `tests/unit/` (mismo convenio; base: T004).
- [ ] T010 [P] [US1] Cerrar brechas de cobertura de `src/financia/contexts/rendicion_cuentas/{domain,application}` con pruebas unitarias en `tests/unit/` (mismo convenio; base: T004).
- [ ] T011 [P] [US1] Cerrar brechas de cobertura de `src/financia/contexts/identidad_auditoria/{domain,application}` con pruebas unitarias en `tests/unit/` (mismo convenio; base: T004).
- [ ] T012 [P] [US1] Cerrar brechas de cobertura de la lógica de negocio de `src/financia_mcp/` con pruebas en `tests/contract/` (mismo convenio; base: T004).
- [ ] T013 [US1] Asociar prueba automatizada a todo escenario Gherkin `Must` sin cobertura (base: T005) y reportar la brecha `Should` restante en `evidence/e3/brecha-bdd.md` (EV-03).
- [ ] T014 [US1] Crear `scripts/verificar_trazabilidad_pruebas.py`: falla (exit 1) si una prueba no declara `rf()/nfr()` o el id no existe en `docs/specs/sdd/requirements.yaml` (EV-02; `data-model.md` §CriterioAceptacion).
- [ ] T015 [US1] Crear `scripts/medir_nfr_e3.py`: orquesta los scripts de medición existentes (`scripts/load_test.py`, `scripts/assistant_latency.py`, etc.) y archiva salida con fecha y comando en `evidence/e3/` para NFR-01..04, NFR-08 y NFR-09 (EV-04; `data-model.md` §ReporteEvals.metricas_nfr).
- [ ] T016 [US1] Ejecutar T014 + T015 + suite con cobertura; guardar reporte de cobertura final (`evidence/e3/cobertura-final.md`) con ≥ 80 % por paquete (EV-01).

**Checkpoint**: US1 completa: cobertura ≥ 80 %, trazabilidad sin huecos `Must`, mediciones NFR reproducibles.

---

## Phase 4: User Story 2 - Golden Dataset de tareas de ingeniería (Priority: P2)

**Goal**: Dataset versionado de ≥ 20 tareas en 4 categorías con criterios verificables automáticamente.

**Independent Test**: `python evals/graders/validador_dataset.py` exit 0 con `tareas: >= 20, categorías: 4/4, controles: 2`.

### Implementation for User Story 2

- [ ] T017 [US2] Crear `evals/graders/validador_dataset.py`: valida las 6 reglas globales de `data-model.md` (ids únicos, trazabilidad RF/INV contra el SDD versionado, criterios con `verificacion`+`comando` ejecutable, ≥ 20 tareas, 4 categorías, 2 tareas de control); exit 2 con archivo, campo y razón (EV-05, EV-06).
- [ ] T018 [P] [US2] Redactar 6 tareas `regla_negocio` en `evals/golden/reglas/T-*.yaml` (formato `contracts/tarea-dorada.md`; `data-model.md` §TareaDorado.criterios ≥ 1 verificable por tarea).
- [ ] T019 [P] [US2] Redactar 6 tareas `defecto` en `evals/golden/defectos/T-*.yaml` (defectos reproducibles contra el sistema real; mismo formato).
- [ ] T020 [P] [US2] Redactar 5 tareas `casos_borde` en `evals/golden/casos-borde/T-*.yaml` (límites exactos de invariantes INV-xxx, vacío, concurrencia; mismo formato).
- [ ] T021 [P] [US2] Redactar 3 tareas `refactor` en `evals/golden/refactor/T-*.yaml` (suite verde antes y después como criterio; mismo formato).
- [ ] T022 [US2] Crear las tareas de control `evals/golden/defectos/T-CTRL-01.yaml` (artefacto bueno, esperado Pass) y `T-CTRL-02.yaml` (prueba engañosa con aserciones vacías, esperado Fail) con sus artefactos candidatos en `evals/golden/defectos/artefactos/` (EV-08, `research.md` D8).
- [ ] T023 [US2] Ejecutar `validador_dataset.py` hasta exit 0; guardar salida en `evidence/e3/dataset-valido.md`.

**Checkpoint**: US2 completa: dataset válido, ≥ 20 tareas, 4 categorías, 2 controles.

---

## Phase 5: User Story 3 - Pipeline de graders: determinista + LLM-as-a-Judge calibrado (Priority: P3)

**Goal**: Pipeline de un solo comando con 2 graders, rúbrica calibrada y reportes versionados.

**Independent Test**: `python evals/run_pipeline.py --juego-control` → T-CTRL-01 Pass, T-CTRL-02 Fail, exit 1; y en modo simulado dos corridas idénticas salvo `corrida_id`.

### Implementation for User Story 3

- [ ] T024 [P] [US3] Crear `evals/graders/heuristica_pruebas.py`: detector AST determinista de pruebas engañosas — aserciones vacías/triviales (`assert True`, única aserción `is not None`), mocks que sustituyen la unidad bajo prueba, pruebas sin aserciones, `assert` dentro de `try/except` que traga fallos (`research.md` D5).
- [ ] T025 [P] [US3] Crear `evals/graders/rubrica.yaml` versión 1.0.0: escala 1-5 con anclas por nivel en español, las 4 dimensiones del curso, `politica_decision` determinista (Pass si toda dimensión ≥ 4 y sin detección de engaño) y `desacuerdo_maximo_aceptado` (EV-08; `data-model.md` §Rubrica).
- [ ] T026 [US3] Crear `evals/graders/adaptador_juez.py`: puerto del juez con adaptador real (`google-genai`, salida JSON validada contra `contracts/rubrica.md`, un reintento) y adaptador simulado determinista (heurísticas de T024 + proxies estáticos mapeados a la misma escala); `google-genai` confinado a este archivo (EV-11; `research.md` D2).
- [ ] T027 [US3] Crear `evals/graders/llm_judge.py`: carga la rúbrica, arma el prompt con enunciado/criterios/artefacto/salida de T024, invoca el adaptador de T026 y emite VeredictoGrader con calificaciones por dimensión y justificación (EV-08; `contracts/rubrica.md`).
- [ ] T028 [US3] Crear `evals/graders/grader_determinista.py`: orquesta compileall, `ruff check`, `mypy`, `skills/arch-guard/scripts/arch_guard.py`, `pytest -q`, `bdd_pytest_sync --strict` y validación de contratos OpenAPI/MCP + esquema del dataset; un verificador que no puede correr → `resultado: error`, nunca Pass (EV-07; `research.md` D4).
- [ ] T029 [US3] Crear `evals/run_pipeline.py`: CLI de `contracts/pipeline-cli.md` (`--tarea|--dataset|--juego-control`, `--juez real|simulado|auto`, `--solo-determinista`, `--salida`), códigos de salida 0/1/2, reporte JSON+Markdown de `contracts/reporte.md` en `evals/reports/` y copia de evidencia en `evidence/e3/` (EV-10, EV-11, EV-12).
- [ ] T030 [US3] Validar el pipeline con el juego de control: T-CTRL-01 Pass en ambos graders, T-CTRL-02 Fail en el juez; guardar corrida en `evidence/e3/` (US3 "Independent Test").
- [ ] T031 [US3] Crear `evals/calibracion/muestra.csv` (≥ 10 artefactos según `data-model.md` §CalibracionJuez.muestra), `evals/calibracion/calibracion_juez.py` (matriz de acuerdo por dimensión y Pass/Fail contra `desacuerdo_maximo_aceptado`) y generar `evals/calibracion/calibracion.md` (EV-09). **Requiere revisión humana del equipo**: los veredictos humanos de la muestra los registra el equipo (única intervención manual del spec).
- [ ] T032 [US3] Ejecutar la corrida completa `--dataset` en modo simulado; verificar reproducibilidad (dos corridas, JSON idéntico salvo `corrida_id`/`fecha`) y archivar el reporte con la tabla exigida por el curso (EV-10, EV-11).

**Checkpoint**: US3 completa: pipeline operativo, juez calibrado, reportes reproducibles.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentación, evidencia y auditoría final.

- [ ] T033 [P] Actualizar `README.md` con la sección del Entregable 3: cómo correr la suite con cobertura, validar el dataset, ejecutar el pipeline de evals y la calibración (referencias a `specs/008-pruebas-evals-graders/quickstart.md`).
- [ ] T034 [P] Actualizar la bitácora de prompts `docs/specs/prompt-logbook-2.md` con las iteraciones PL de este spec (técnica, iteraciones, sesiones).
- [ ] T035 Ejecutar la validación completa de `specs/008-pruebas-evals-graders/quickstart.md` (7 escenarios) y archivar salidas en `evidence/e3/`.
- [ ] T036 Auditoría final: `rtm_audit.py --write` (0 errores) + `arch_guard.py` (0 errores) + `bdd_pytest_sync --strict`; commit solo con 0 errores (principio V).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately.
- **Foundational (Phase 2)**: Depends on T002 (config de cobertura). BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Phase 2 (línea base T004/T005).
- **US2 (Phase 4)**: Depends on T001 (estructura); independiente de US1.
- **US3 (Phase 5)**: Depends de US2 (dataset con controles T022) y de T024/T025.
- **Polish (Phase 6)**: Depends on all user stories.

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational - No dependencies on other stories.
- **User Story 2 (P2)**: Can start after T001 - Independiente de US1.
- **User Story 3 (P3)**: Depende del dataset de US2 (tareas + controles) y de la rúbrica/detector propios.

### Within Each User Story

- Cobertura por contexto antes del reporte final (US1).
- Validador antes de redactar tareas en volumen (US2): T017 → T018..T023.
- Detector y rúbrica antes del juez; juez y grader antes del pipeline (US3): T024/T025 → T026/T027/T028 → T029.

### Parallel Opportunities

- T006..T012 (brechas de cobertura por contexto) son todas [P].
- T018..T021 (categorías del dataset) son todas [P].
- T024 y T025 son [P] entre sí.
- US1 y US2 pueden avanzar en paralelo tras Phase 2.

---

## Parallel Example: User Story 1

```bash
# Launch coverage-gap tasks together (different contexts, no file conflicts):
Task: "Cerrar brechas de cobertura gestion_fondos en tests/unit/"
Task: "Cerrar brechas de cobertura ejecucion_gastos en tests/unit/"
Task: "Cerrar brechas de cobertura financia_mcp en tests/contract/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (línea base)
3. Complete Phase 3: US1 (suite ≥ 80 %)
4. **STOP and VALIDATE**: cobertura ≥ 80 % + `--strict` exit 0

### Incremental Delivery

1. Setup + Foundational → línea base lista
2. US1 → suite con cobertura (MVP)
3. US2 → dataset válido (el pipeline ya tiene qué evaluar)
4. US3 → graders + calibración (veredicto completo)
5. Polish → README, bitácora, evidencia, auditoría y commit

---

## Notes

- [P] tasks = different files, no dependencies
- T031 es la única tarea con intervención humana obligatoria (veredictos de calibración del equipo).
- Commit después de cada fase con `rtm-audit` en 0 errores.
