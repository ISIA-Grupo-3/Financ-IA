# Implementation Plan: Skills de verificación/evals/seguridad y revisión humana (Entregable 3, punto 4)

**Branch**: `010-skills-revision-humana` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/010-skills-revision-humana/spec.md`

## Summary

Crear la capa de control sobre la IA del Entregable 3 con tres piezas: (1) la
Skill `test-quality-guard` (`skills/test-quality-guard/`) que evalúa
deterministamente la calidad de las pruebas generadas por IA en tres
dimensiones — engaños (reutilizando `evals/graders/heuristica_pruebas.py`),
trazabilidad `rf()/nfr()/seg()` (reutilizando el parsing de
`bdd-pytest-sync`) y casos borde (heurística documentada) — con veredicto
Pass/Fail por dimensión y mapeo a la escala 1-5 de
`evals/graders/rubrica.yaml`; (2) la Skill `seg-code-audit`
(`skills/seg-code-audit/`) que audita la seguridad del código generado
orquestando la batería `tests/security/`, la auditoría de dependencias
(offline por defecto) y un barrido de secretos del árbol versionado; (3) el
informe de revisión humana (`docs/e3/informe-revision-humana.md`) con los
defectos ocultos, falsos positivos y brechas REALES de PL-15/PL-16 en tabla
defecto → detección → corrección → evidencia. Ambas Skills se integran al
grader determinista como verificaciones nuevas del repo (SK-11) y dejan
evidencia en `evidence/e3/` (SK-03, SK-07).

## Technical Context

**Language/Version**: Python 3.12+ (AST estándar, `pathlib`, `subprocess`,
`re`, `json`); el host usa `.venv/bin/python` (venv con
`requirements*.txt`; `ruff` viene del flake).

**Primary Dependencies**: cero dependencias nuevas. Las Skills reutilizan:
PyYAML (rúbrica), pytest (batería), `scripts/auditar_dependencias.py`
(packaging, pip-audit/snapshot). Sin red y sin claves externas.

**Storage**: sistema de archivos. Skills en `skills/{test-quality-guard,
seg-code-audit}/`, evidencia en `evidence/e3/`, informe en `docs/e3/`.
Sin base de datos.

**Testing**: cada Skill se valida con (a) corrida oficial sobre el repo real
(→ `evidence/e3/`), (b) mutaciones de regresión sobre copia (→ `REVISION.md`):
`test-quality-guard` debe fallar ante una prueba engañosa inyectada y una
prueba sin trazabilidad; `seg-code-audit` debe fallar ante un secreto
versionado inyectado. El grader `--repo` integra ambas (SK-11).

**Target Platform**: Linux (NixOS; `ruff` del PATH del flake) y cualquier
entorno con el venv del repositorio.

**Performance Goals**: `test-quality-guard` sobre `tests/` ≤ 10 s;
`seg-code-audit` offline ≤ 120 s (la batería de seguridad domina).

**Constraints**: un solo comando por Skill (SK-02, SK-06); determinista, sin
IA ni red (SK-01, SK-05); nunca Pass por omisión; commit solo con
`rtm-audit --write` 0 errores y `arch-guard` 0 violaciones; mypy en 0 errores
en 159 archivos — no se rompe; `bdd-pytest-sync --strict` sigue en 24/24.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio / regla | Veredicto | Justificación |
| :--- | :--- | :--- |
| I. Especificación como fuente de verdad | ✅ | Los `SK-xx` son requisitos de proceso; `docs/specs/sdd/*` y la RTM no se modifican. |
| II. DDD estricto | ✅ | No se tocan agregados, glosario ni escenarios. |
| III. Confirmación humana obligatoria | ✅ | No se toca el flujo de negocio; las Skills refuerzan el control humano sobre la IA (punto 4 del curso). |
| IV. Sobre-ejecución bloqueante | ✅ | Sin cambios en la lógica de negocio. |
| V. Verificación determinista externa | ✅ | Las Skills son verificadores deterministas externos al modelo que generó el código; el grader las ejecuta; commit solo con 0 errores de `rtm-audit`. |
| VI. Simplicidad y trazabilidad | ✅ | Cada Skill declara entrada, reglas, salida y evidencia; los hallazgos citan archivo y línea. |
| E2-04. Pruebas trazables | ✅ | La dimensión `trazabilidad_requisitos` hereda la política: prueba sin marcador → Fail. |
| E2-05. Medición reproducible | ✅ | SK-03/SK-07: evidencia con fecha, comando y salida; "no medido" declarado donde aplique. |

**Violaciones**: ninguna. No hay entradas en Complexity Tracking fuera de las
resueltas en `research.md` §4.

## Project Structure

### Documentation (this feature)

```text
specs/010-skills-revision-humana/
├── plan.md                        # This file (/speckit.plan command output)
├── research.md                     # Phase 0 output
├── data-model.md                   # Phase 1 output
├── quickstart.md                   # Phase 1 output
├── contracts/
│   ├── skill-test-quality-guard.md # Contrato: dimensiones, escala, salidas (SK-01..SK-04)
│   ├── skill-seg-code-audit.md     # Contrato: verificaciones, secretos, salidas (SK-05..SK-08)
│   └── informe-revision-humana.md  # Contrato: tabla y fuentes del informe (SK-09, SK-10)
├── checklists/requirements.md      # Gate de specify
└── tasks.md                        # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
skills/test-quality-guard/          # NUEVO — SK-01..SK-04
├── SKILL.md
├── scripts/test_quality_guard.py
└── REVISION.md
skills/seg-code-audit/              # NUEVO — SK-05..SK-08
├── SKILL.md
├── scripts/seg_code_audit.py
└── REVISION.md
docs/e3/informe-revision-humana.md  # NUEVO — SK-09, SK-10
evals/graders/grader_determinista.py  # INTEGRADO — SK-11: 2 verificaciones nuevas
evidence/e3/test-quality-guard.md    # Evidencia corrida oficial (SK-03)
evidence/e3/seg-code-audit.md        # Evidencia corrida oficial (SK-07)
evidence/e3/README.md                # Tabla de la evidencia nueva
skills/README.md                    # Las 2 Skills nuevas
README.md                            # §15 nueva
docs/specs/prompt-logbook-2.md       # PL-17
```

## Phase 0: Research

Ver `research.md`. Hallazgos clave: toda la infraestructura que el curso
pide "envolver" ya existe (detector, rúbrica, marcadores, batería, auditoría
de dependencias); las 4 Skills de E1/E2 no cubren calidad de pruebas ni
seguridad orquestada; los materiales reales del informe de revisión humana
están verificados en PL-15/PL-16, código y evidencia.

## Phase 1: Design

### 1.1 Skill `test-quality-guard` (SK-01..SK-04)

Script `skills/test-quality-guard/scripts/test_quality_guard.py`:

1. **Entrada**: ruta a un archivo o directorio de pruebas (por defecto
   `tests/`); opcionalmente artefactos del Golden Dataset. Recorre
   `test_*.py`.
2. **Dimensión `pruebas_enganosas`**: importa `analizar()` de
   `evals/graders/heuristica_pruebas.py` (sys.path) y la aplica por
   archivo; Fail si algún archivo tiene hallazgos; calificación 1-5 mapeada
   desde la rúbrica (nivel 1 = engaño detectado).
3. **Dimensión `trazabilidad_requisitos`**: importa el parsing de
   `bdd_pytest_sync.py` (`cargar_pruebas`) y hereda su semántica; Fail si
   alguna prueba queda sin `rf()/nfr()/seg()` o con id inválido (E2-04,
   EV-02, SEG-05).
4. **Dimensión `casos_borde`**: heurística determinista por árbol de
   pruebas — cuenta pruebas con camino negativo (`pytest.raises`) y
   parametrizaciones de límites; umbral y fórmula en el contrato; lo que la
   heurística no mide se declara (no sustituye al juez).
5. **Salida**: reporte legible por dimensión (Pass/Fail + calificación donde
   aplique + hallazgos archivo:línea) y `--json`; exit 0/1/2 (SK-02).
6. **`REVISION.md`**: decisiones de alcance, revisión de la primera versión,
   corrida oficial y mutaciones M1 (prueba engañosa inyectada) y M2 (prueba
   sin trazabilidad inyectada) sobre copia.

### 1.2 Skill `seg-code-audit` (SK-05..SK-08)

Script `skills/seg-code-audit/scripts/seg_code_audit.py`:

1. **V-batería**: `pytest tests/security -m seg -q` (subprocess, timeout);
   Fail si no está en verde.
2. **V-dependencias**: `scripts/auditar_dependencias.py --offline`
   (determinista, snapshot con fecha de corte); `--online` opcional; Fail si
   hay hallazgos o "no medido".
3. **V-secretos**: barrido propio del árbol versionado (git ls-files):
   regex de tokens/keys (Bearer, AKIA, AIza, sk-, ghp_, contraseñas
   hardcodeadas), `.env` no versionado, `.env.example` solo placeholders;
   exclusiones legítimas documentadas (fixtures de ataque declarados,
   placeholders, el propio script); Fail con archivo:línea por hallazgo.
4. **Salida**: veredicto Pass/Fail por verificación + `--json`; exit 0/1/2
   (SK-06).
5. **`REVISION.md`**: revisión humana, corrida oficial y mutación M1
   (secreto inyectado en un archivo versionado de la copia → Fail).

### 1.3 Informe de revisión humana (SK-09, SK-10)

`docs/e3/informe-revision-humana.md`: introducción (qué es el control humano
sobre la IA en este proyecto), tabla defecto → dónde se detectó → quién/cómo
se corrigió → evidencia con los 6+ materiales reales de `research.md` §3,
y conclusión (qué patrón muestra: la IA genera código que aparenta correcto;
los verificadores deterministas + revisión humana lo exponen). Cada fila
cita su fuente (PL-15/PL-16, archivo de evidencia, código).

### 1.4 Integración al grader (SK-11, SK-12)

`grader_determinista.py::verificar_repo` añade:
`calidad_pruebas_test_quality_guard` (invoca el script de la Skill sobre
`tests/`) y `auditoria_seguridad_seg_code_audit` (invoca el script
offline). Se conservan las 8 verificaciones existentes (incluida
`audit_dependencias` del spec 009): las Skills orquestan los mismos
verificadores subyacentes, no los duplican. Un regreso → REPO Fail (SK-12).

### 1.5 Documentación

- `SKILL.md` por Skill con el formato de `arch-guard` (frontmatter, cuándo
  usar, entrada, reglas, uso con comando ejecutable, salida, códigos de
  salida, límites conocidos, evidencia).
- `skills/README.md`: las 2 Skills nuevas.
- `README.md` §15: cómo ejecutar ambas Skills, el informe de revisión humana
  y su papel en los gates.
- `evidence/e3/README.md`: tabla de la evidencia nueva.
- PL-17 en la bitácora.

## Complexity Tracking

| Item | Status |
| :--- | :--- |
| Reutilizar `heuristica_pruebas.py` sin copiarlo | Resuelto en §1.1.2: import por sys.path; misma semántica, un solo dueño. |
| Reutilizar el parsing de marcadores de `bdd_pytest_sync.py` | Resuelto en §1.1.3: import del módulo (funciones puras); la Skill no re-implementa la política E2-04. |
| Heurística de casos borde sin ruido | Resuelto en §1.1.4 + contrato: heurística acotada y documentada; lo no medible se declara; el juez conserva la dimensión subjetiva. |
| Secret-scanning sin duplicar `test_seg_v3` | Resuelto en §1.2.3 + `research.md` R2: la Skill es el orquestador standalone; la prueba pytest queda como regresión; exclusiones documentadas. |
| Grader sin duplicar verificaciones | Resuelto en §1.4: 2 verificaciones nuevas que invocan las Skills; las 8 existentes intactas. |

## Tasks - NOT created yet

`tasks.md` se genera con `/speckit.tasks` (Phase 2). Los gates de commit:
`rtm-audit --write` 0 errores + `arch-guard` 0 violaciones + suite completa
en verde + mypy 0 errores + ruff limpio + `bdd-pytest-sync --strict` +
`grader_determinista --repo` PASS con las verificaciones nuevas.
