---
name: test-quality-guard
description: >
  Skill determinista de calidad de las PRUEBAS generadas por IA (Entregable 3,
  punto 4). Evalúa el árbol de pruebas en tres dimensiones con la rúbrica del
  spec 008: detección de pruebas engañosas (reutiliza
  evals/graders/heuristica_pruebas.py), trazabilidad rf()/nfr()/seg() (reutiliza
  el parsing de bdd-pytest-sync) y cobertura de casos borde (heurística
  documentada). Emite veredicto Pass/Fail por dimensión y calificación 1-5
  donde la rúbrica lo permite. Sin IA y sin red. Ejecutar:
  .venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py
---

# test-quality-guard — Guardián de calidad de pruebas IA

Verificador determinista y externo al modelo que generó las pruebas. Es la
Skill de "generación de pruebas de casos borde y evaluación de calidad con
rúbricas" del punto 4 del Entregable 3: **reutiliza** el detector de pruebas
engañosas y la rúbrica 1-5 del spec 008, y la política de trazabilidad
E2-04 — no duplica ningún verificador.

## Cuándo usarlo

- Antes de integrar pruebas generadas por IA (junto con el grader determinista).
- Al cerrar una sesión que añada o modifique pruebas en `tests/`.
- Para auditar un artefacto candidato del Golden Dataset antes de juzgarlo.
- En CI, junto con `pytest`, `arch-guard`, `bdd-pytest-sync` y `rtm-audit`.

## Entrada

- Por defecto: `tests/` (todo `test_*.py` del árbol).
- Un archivo o directorio concreto (p. ej.
  `evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py`).

## Reglas (dimensiones)

| Dimensión | Verifica | Fail si... | Fuente reutilizada |
| :--- | :--- | :--- | :--- |
| **pruebas_enganosas** | Aserciones vacías/triviales, pruebas sin aserciones, mocks que sustituyen la unidad, afirmaciones sobre mocks, aserciones tragadas. | algún archivo tiene un hallazgo del detector. | `evals/graders/heuristica_pruebas.py::analizar` (import, sin copia). |
| **trazabilidad_requisitos** | Toda prueba `test_*` declara `rf()/nfr()/seg()` (decorador, docstring o `pytestmark`) con id existente. | alguna prueba queda huérfana o con id inválido. | `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py::cargar_pruebas` + ids válidos de `requirements.yaml` y spec 009. |
| **casos_borde** | Proporción de pruebas con camino negativo (`pytest.raises`/`warns`). | proporción < 10 % del árbol (con ≥ 10 funciones test). | Heurística AST propia documentada en el contrato. |

- **Escala 1-5** (mapeada desde `evals/graders/rubrica.yaml`):
  `pruebas_enganosas`: 1 = engaño detectado, 4 = sin engaños (el 5 lo juzga
  el LLM-as-a-Judge); `casos_borde`: ≥ 30 % → 5, ≥ 20 % → 4, ≥ 10 % → 3,
  > 0 → 2, 0 % → 1. `trazabilidad_requisitos` es binaria (política E2-04).
- **No aplica** (se declara, no se finge): `trazabilidad_requisitos` fuera de
  `tests/` (los artefactos del Golden Dataset no son pruebas del repo);
  `casos_borde` con menos de 10 funciones test (muestra insuficiente; la
  pertinencia de los casos borde al dominio la juzga el LLM-as-a-Judge).
- Las dimensiones `calidad_codigo` y `legibilidad` de la rúbrica **no** las
  emite esta Skill: siguen siendo del LLM-as-a-Judge (EV-08).

## Uso

```bash
# Auditoría del árbol de pruebas (por defecto tests/):
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py

# Un artefacto concreto (control engañoso del Golden Dataset):
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py \
  evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py

# Salida JSON para CI:
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py --json
```

## Salida

- Legible: por dimensión, `PASS`/`FAIL` + calificación (donde aplique) +
  hallazgos `archivo:línea — detalle`; resumen final.
- `--json`: `{skill, raiz, archivos, dimensiones: [{nombre, veredicto,
  calificacion, hallazgos|huerfanas|...}], resultado, fecha}`.
- Evidencia de la corrida oficial: `evidence/e3/test-quality-guard.md`
  (fecha, comando y salida — regla E2-05).

## Códigos de salida

| Código | Condición |
| :--- | :--- |
| `0` | Todas las dimensiones aplicables en Pass. |
| `1` | Alguna dimensión aplicable en Fail. |
| `2` | La ruta no existe, no hay `test_*.py`, o un archivo no se puede analizar (error). Nunca Pass por omisión. |

## Límites conocidos

- Estática: no ejecuta las pruebas (eso es `pytest`/grader); no comprueba que
  una prueba pase, solo su calidad declarativa.
- La calificación de `casos_borde` es un proxy determinista (presencia de
  caminos negativos), no un juicio de pertinencia al dominio.
- Depende de las interfaces estables de `heuristica_pruebas.py` y
  `bdd_pytest_sync.py` (misma rama, mismo dueño): si cambian, esta Skill
  hereda el cambio sin copia que envejezca.

## Evidencia

- Corrida oficial sobre `tests/`: `evidence/e3/test-quality-guard.md`.
- Revisión humana, decisiones de alcance y mutaciones M1/M2:
  `skills/test-quality-guard/REVISION.md`.
- Contrato: `specs/010-skills-revision-humana/contracts/skill-test-quality-guard.md`.
