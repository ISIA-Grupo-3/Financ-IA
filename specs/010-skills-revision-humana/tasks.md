# Tasks: Skills de verificación/evals/seguridad y revisión humana (Entregable 3, punto 4)

**Input**: Design documents from `/specs/010-skills-revision-humana/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Cada Skill ES un verificador: sus tareas de validación son la corrida oficial sobre el repo real y las mutaciones de regresión sobre copia (criterio "Independent Test" del spec).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g. US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- Repositorio único: `src/`, `tests/`, `evals/`, `evidence/`, `scripts/`, `skills/`, `specs/`, `docs/` en la raíz.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Estructura de las dos Skills y del directorio de docs.

- [ ] T001 [P] Crear `skills/test-quality-guard/` con `SKILL.md` (frontmatter `name`/`description`, cuándo usar, entrada, reglas, uso con comando ejecutable, salida, códigos de salida, límites, evidencia) según `contracts/skill-test-quality-guard.md` (SK-01).
- [ ] T002 [P] Crear `skills/seg-code-audit/` con `SKILL.md` según `contracts/skill-seg-code-audit.md` (SK-05).
- [ ] T003 [P] Crear `docs/e3/` (si no existe) para el informe de revisión humana.

---

## Phase 2: User Story 1 - Skill `test-quality-guard` (Priority: P1) 🎯 MVP

**Goal**: Verificador determinista de calidad de pruebas IA con veredicto por dimensión.

**Independent Test**: corrida sobre `tests/` en Pass; T-CTRL-02 detectado como engañoso; mutaciones M1/M2 en Fail.

### Implementation for User Story 1

- [ ] T004 Implementar `skills/test-quality-guard/scripts/test_quality_guard.py` (SK-01, SK-02): tres dimensiones — `pruebas_enganosas` importando `analizar` de `evals/graders/heuristica_pruebas.py`, `trazabilidad_requisitos` importando `cargar_pruebas` de `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py`, `casos_borde` con heurística AST propia (`pytest.raises` + parametrizaciones, umbrales del contrato); veredicto Pass/Fail por dimensión + calificación 1-5 donde aplique (`rubrica.yaml`); salida legible + `--json`; exit 0/1/2; anotaciones mypy completas.
- [ ] T005 Validar contra el repo real: corrida sobre `tests/` (3 dimensiones Pass) y sobre `evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py` (engaño detectado, control positivo del detector).
- [ ] T006 Ejecutar la corrida oficial y archivarla en `evidence/e3/test-quality-guard.md` con fecha, comando y salida (SK-03, E2-05).
- [ ] T007 Mutaciones de regresión sobre copia (SK-04): M1 prueba con `assert True` inyectada → `pruebas_enganosas` Fail; M2 `test_*` sin marcador → `trazabilidad_requisitos` Fail; ambas con exit 1. Registrar decisiones de alcance, revisión humana y salidas reales en `skills/test-quality-guard/REVISION.md`.

**Checkpoint**: Skill 1 operativa con evidencia y revisión humana registrada.

---

## Phase 3: User Story 2 - Skill `seg-code-audit` (Priority: P1) 🎯 MVP

**Goal**: Auditoría de seguridad determinista del código IA en un solo comando.

**Independent Test**: corrida offline en Pass (batería 20/20, dependencias snapshot sin hallazgos, secretos 0); mutación M1 (secreto inyectado) en Fail.

### Implementation for User Story 2

- [ ] T008 Implementar `skills/seg-code-audit/scripts/seg_code_audit.py` (SK-05, SK-06): V-batería (`pytest tests/security -m seg -q`, timeout 300 s), V-dependencias (`scripts/auditar_dependencias.py --offline`; `--online` opcional), V-secretos (barrido de `git ls-files` con las regex y exclusiones del contrato); veredicto Pass/Fail por verificación; salida legible + `--json` (fragmento de secreto recortado); exit 0/1/2; anotaciones mypy completas.
- [ ] T009 Validar contra el repo real: corrida offline completa en verde; verificar que las exclusiones legítimas no generan falsos positivos (placeholders, fixtures declarados).
- [ ] T010 Ejecutar la corrida oficial y archivarla en `evidence/e3/seg-code-audit.md` con fecha, comando y salida (SK-07, E2-05).
- [ ] T011 Mutación de regresión sobre copia (SK-08): M1 archivo versionado con token real inyectado → `secretos` Fail con archivo:línea, exit 1. Registrar revisión humana, relación con `test_seg_v3_secretos.py` y salidas reales en `skills/seg-code-audit/REVISION.md`.

**Checkpoint**: Skill 2 operativa con evidencia y revisión humana registrada.

---

## Phase 4: User Story 3 - Informe de revisión humana (Priority: P1)

**Goal**: Informe con ejemplos reales de defectos/falsos positivos/brechas de la IA.

**Independent Test**: cada fila de la tabla cita una fuente real (PL-15/PL-16, `evidence/`, código); cubre los tres tipos exigidos por el curso.

### Implementation for User Story 3

- [ ] T012 Redactar `docs/e3/informe-revision-humana.md` según `contracts/informe-revision-humana.md` (SK-09, SK-10): estructura obligatoria, tabla con columnas exactas y los 10 materiales reales del inventario; añadir cualquier defecto nuevo surgido en esta implementación (con fuente y PL-17).

**Checkpoint**: Informe trazable, listo para derivar la sección 5 del informe final.

---

## Phase 5: User Story 4 - Integración al grader y documentación (Priority: P2)

**Goal**: Las Skills corren dentro del grader `--repo` y la documentación las registra.

**Independent Test**: `grader_determinista.py --repo` con `calidad_pruebas_test_quality_guard [pass]` y `auditoria_seguridad_seg_code_audit [pass]` además de las 8 existentes.

### Implementation for User Story 4

- [ ] T013 Integrar las 2 verificaciones nuevas a `evals/graders/grader_determinista.py::verificar_repo` (SK-11): `calidad_pruebas_test_quality_guard` y `auditoria_seguridad_seg_code_audit` invocando los scripts de las Skills con el intérprete actual; las 8 verificaciones existentes intactas; un regreso → REPO Fail (SK-12).
- [ ] T014 [P] Actualizar `skills/README.md` con las 2 Skills nuevas y `evidence/e3/README.md` con la tabla de evidencia del punto 4 (SK-03, SK-07).
- [ ] T015 [P] Añadir la sección **§15** del `README.md`: Skills de control sobre la IA — cómo ejecutar ambas Skills, el informe de revisión humana y su papel en los gates (SK-01..SK-12).
- [ ] T016 [P] Registrar la entrada **PL-17** en `docs/specs/prompt-logbook-2.md`: sesión del spec 010, técnica, qué falló, refinamiento, verificación y artefactos.
- [ ] T017 Gates finales de commit (SK-12, EV-12): `rtm-audit --write` (0 errores), `arch-guard` (0 violaciones), suite completa en verde con cobertura ≥ 80 %, `ruff` limpio, `mypy` 0 errores, `bdd-pytest-sync --strict` (24/24, 0 huérfanas), `grader_determinista --repo` PASS con las verificaciones nuevas; commit del spec 010.

---

## Verification Checkpoints

| Al terminar | Verificación |
| :--- | :--- |
| Phase 1 | `skills/{test-quality-guard,seg-code-audit}/SKILL.md` con frontmatter válido; `docs/e3/` existe. |
| Phase 2 | Corrida sobre `tests/` en Pass; T-CTRL-02 detectado; `evidence/e3/test-quality-guard.md` + `REVISION.md` con M1/M2. |
| Phase 3 | Corrida offline en Pass; `evidence/e3/seg-code-audit.md` + `REVISION.md` con M1. |
| Phase 4 | Informe con tabla completa y fuentes reales verificables. |
| Phase 5 | Grader `--repo` PASS con 10 verificaciones; PL-17 y README §15; gates de commit en verde. |
