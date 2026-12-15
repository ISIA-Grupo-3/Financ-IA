# Tasks: Seguridad del código generado por IA y análisis de vulnerabilidades (Entregable 3, punto 3)

**Input**: Design documents from `/specs/009-seguridad-codigo-ia/`

**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, threat-model.md, contracts/

**Tests**: Este feature ES una batería de pruebas negativas: las tareas de verificación están integradas en cada historia (criterio "Independent Test" del spec).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Repositorio único: `src/`, `tests/`, `evals/`, `evidence/`, `scripts/`, `skills/`, `specs/` en la raíz.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Marcador de trazabilidad y estructura de la capa de seguridad.

- [X] T001 Registrar el marcador `seg(id)` en `pyproject.toml` (`[tool.pytest.ini_options].markers`) y crear `tests/security/__init__.py` (SEG-04, SEG-05; `contracts/marcador-seg.md`).
- [X] T002 [P] Extender `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py`: aceptar el marcador `seg` en decoradores/docstrings con ids `SEG-\d{2}`, cargar los ids válidos desde `specs/009-seguridad-codigo-ia/spec.md` y tratarlos como trazabilidad válida (no huérfana); `--strict` y el emparejamiento Must no cambian (SEG-05; `contracts/marcador-seg.md`). Verificar que `scripts/verificar_trazabilidad_pruebas.py` hereda sin cambios.
- [X] T003 [P] Crear `evals/seguridad/snapshot-dependencias.json` con `fecha_corte` y `vulnerabilidades` (vacío si no hay CVEs a la fecha; `contracts/auditoria-dependencias.md`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Fixtures de seguridad y evidencia "antes" capturada contra el código SIN endurecer.

**⚠️ CRITICAL**: La corrida "antes" (T006) solo es honesta si se ejecuta ANTES de aplicar el endurecimiento (T013). No reordenar.

- [X] T004 Crear `tests/security/conftest.py`: fixtures de organización+usuario sembrados (vía `UsuarioSqlAlchemyRepository`), segundo tenant para los ataques cross-tenant, y el doble vulnerable de control relajado para V2 (SEG-04; `data-model.md` §PruebaNegativa).
- [X] T005 Escribir `tests/security/test_seg_v1_control_acceso.py` (9 pruebas: `research.md` §3 #1–8 + regresión SEG-12): lectura cross-tenant (convenio, gasto, auditoría), confirmación cross-tenant, escalamiento `X-Rol: admin`, usuario inexistente, agente con `X-Actor-Tipo: Humano`/`gastos:write`, MCP `confirmar=true` (SEG-03, SEG-08).
- [X] T006 Ejecutar `pytest tests/security -m seg -q` contra el código SIN endurecer y guardar la salida en `evidence/e3/seguridad-antes.md` con fecha, comando y estado del código: los ataques de membresía/rol triunfan (rojo) (SEG-06; `contracts/evidencia-antes-despues.md`).

**Checkpoint**: Evidencia "antes" capturada. El endurecimiento puede empezar.

---

## Phase 3: User Story 3 - Endurecimiento real (Priority: P1) 🎯 MVP

**Goal**: Vulnerabilidades reales corregidas en `src/`; suite completa en verde; demo operativa.

**Independent Test**: `pytest tests/security -m seg -q` en verde (los ataques V1 bloqueados) + suite completa `pytest -q --cov` en verde + recorrido de demo del README operativo.

### Implementation for User Story 3

- [X] T007 Endurecer `src/financia/api/deps.py::obtener_actor` (SEG-08): validar membresía `usuario_id` ↔ `organizacion_id` y estado activo contra `identidad.usuarios`, resolver el rol efectivo desde el registro y rechazar `X-Rol` que no coincida; 401 genérico sin revelar la condición fallida; consulta de solo lectura con la sesión del request o corta del `sessionmaker`; anotaciones mypy completas (`CursorResult` si hay `rowcount`).
- [X] T008 Ajustar los helpers de pruebas de integración (`tests/integration/api_helpers.py` y donde aplique) para sembrar el usuario de prueba en su organización, de modo que la suite existente (169) siga en verde tras T007 (SEG-08).
- [X] T009 Verificar que el agente MCP no puede escalar por ninguna vía tras T007 (token de servicio + `X-Actor-Tipo`, `X-Scopes`, `confirmar=true`): ejecutar las pruebas 7–8 de T005 y las de contrato MCP existentes (SEG-08, constitución III).
- [X] T010 Ejecutar la suite completa `pytest -q --cov --cov-config=tests/coverage/.coveragerc` (≥ 80 %, sin bajar la cobertura del spec 008) + `ruff` + `mypy` (0 errores) + `arch-guard` (0 violaciones): todo en verde tras el endurecimiento (SEG-08).
- [X] T011 Ejecutar el recorrido de demostración del README (secciones 4–5, al menos pasos 1, 2, 4 y 9) con las identidades sembradas: la demo sigue operativa (SEG-08, escenario de aceptación 4 de US3).

**Checkpoint**: Endurecimiento real aplicado sin regresiones.

---

## Phase 4: User Story 2 - Batería de ≥ 15 pruebas negativas (Priority: P1) 🎯 MVP

**Goal**: 20 pruebas negativas en verde contra el sistema endurecido, con evidencia antes/después.

**Independent Test**: `pytest tests/security -m seg -q` → 20 passed; `evidence/e3/seguridad-{antes,despues}.md` versionados con fecha, comando y salida.

### Implementation for User Story 2

- [X] T012 [P] Escribir `tests/security/test_seg_v2_inyeccion.py` (4 pruebas, `research.md` §3 #9–12): SQLi en path/query (ORM parametrizado + doble vulnerable en fixture declarado «control relajado»), prompt injection directa e indirecta en el RAG, log injection en `X-Request-ID`/`Idempotency-Key` (SEG-03, SEG-07).
- [X] T013 [P] Escribir `tests/security/test_seg_v3_secretos.py` (3 pruebas, #13–15): secret-scanning del árbol versionado (regex de tokens/keys, placeholders de `.env.example` excluidos), logs de acceso y jsonl de LLM sin token ni datos personales, errores 401/403 sin eco del token, `.env` en `.gitignore` y `.env.example` sin secretos reales (SEG-03, SEG-07).
- [X] T014 [P] Escribir `tests/security/test_seg_v5_parametros.py` (2 pruebas, #18): `pageSize` desbordado acotado, `valor` negativo y `fechaSoporte` fuera de vigencia → errores controlados 4xx sin fuga interna (SEG-07).
- [X] T015 Ejecutar la batería completa tras el endurecimiento y guardar la salida en `evidence/e3/seguridad-despues.md` (20/20 en verde, fecha, comando) (SEG-04, SEG-06).

**Checkpoint**: Batería completa en verde (20/20); evidencia antes/después versionada.

---

## Phase 5: User Story 4 - Auditoría de dependencias e integración al grader (Priority: P2)

**Goal**: Verificación de seguridad integrada al grader determinista y al commit.

**Independent Test**: `python scripts/auditar_dependencias.py` exit 0; `python evals/graders/grader_determinista.py --repo` con `audit_dependencias [pass]`.

### Implementation for User Story 4

- [X] T016 Agregar `pip-audit` a `requirements-dev.txt` (rango fijado; existe en PyPI) e instalarlo en el venv (SEG-10).
- [X] T017 Crear `scripts/auditar_dependencias.py` según `contracts/auditoria-dependencias.md`: anti-alucinación vía `importlib.metadata`, CVEs vía pip-audit (con red) o snapshot (offline, con `fecha_corte`), "no medido" declarado si no hay vía, exit 0/1/2, salida JSON con `--json` (SEG-10).
- [X] T018 [P] Escribir `tests/security/test_seg_v4_dependencias.py` (2 pruebas, #16–17): requirements resuelven a distribuciones reales; sin CVEs conocidos según el modo disponible (invoca la lógica del script, no lo re-implementa) (SEG-10).
- [X] T019 Regenerar el snapshot con pip-audit (si hay red) y archivar la corrida oficial en `evidence/e3/dependencias-audit.md` con fecha, comando y salida (SEG-10, E2-05).
- [X] T020 Integrar la verificación `audit_dependencias` a `evals/graders/grader_determinista.py::verificar_repo` (invoca el script con el intérprete actual; sin duplicar verificadores) y ejecutar `--repo` completo: todas en pass (SEG-11, SEG-12).
- [X] T021 Prueba de regreso de seguridad (SEG-12): retirar temporalmente el control de membresía (monkeypatch en una prueba) y verificar que la suite falla; documentar el resultado en `evidence/e3/seguridad-despues.md`.

---

## Phase 6: User Story 1+3 - Documentación y cierre (Priority: P2)

**Goal**: Modelado versionado, bitácora PL-16, README §14 y evidencia completa.

**Independent Test**: `rtm-audit --write` 0 errores; `arch-guard` 0 violaciones; `verificar_trazabilidad_pruebas.py` 0 huérfanas; README reproducible.

- [X] T022 [P] Registrar la entrada **PL-16** en `docs/specs/prompt-logbook-2.md`: defectos de seguridad generados por IA (H-1 membresía, H-2 rol por cabecera en `deps.py`, Entregable 2), vector asociado, corrección aplicada y verificación (SEG-09).
- [X] T023 [P] Actualizar `evidence/e3/README.md` con la tabla de la evidencia nueva del punto 3 (antes/después, dependencias) (SEG-06).
- [X] T024 Crear la sección **§14** del `README.md`: seguridad del código generado por IA — modelado (link a `threat-model.md`), cómo ejecutar la batería, la auditoría de dependencias, la corrida antes/después y los gates (SEG-04..SEG-12).
- [X] T025 Gates finales de commit: `rtm-audit --write` (0 errores), `arch-guard` (0 violaciones), suite completa en verde, `bdd-pytest-sync --strict` (24/24 Must, 0 huérfanas con `seg()`), `grader_determinista --repo` pass; commit del spec 009 (SEG-11, EV-12).

---

## Verification Checkpoints

| Al terminar | Verificación |
| :--- | :--- |
| Phase 2 | `pytest tests/security -m seg -q` con ataques V1 en rojo; `seguridad-antes.md` versionado. |
| Phase 3 | Batería V1 en verde; suite completa + mypy + ruff + arch-guard en verde; demo operativa. |
| Phase 4 | 20 passed; `seguridad-despues.md` versionado. |
| Phase 5 | `auditar_dependencias.py` exit 0; `grader_determinista --repo` pass con `audit_dependencias`. |
| Phase 6 | `rtm-audit --write` 0 errores; `arch-guard` 0 violaciones; PL-16, README §14 y evidencia completos. |
