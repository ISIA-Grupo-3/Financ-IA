# Quickstart — Spec 008: Pruebas de software y evals del proceso asistido por IA

**Fecha**: 2026-12-15 · **Spec**: [spec.md](spec.md) · **Plan**: [plan.md](plan.md)

Guía de validación de extremo a extremo. Comandos desde la raíz del
repositorio con el venv del proyecto (`.venv/bin/python` en Linux;
`.venv\Scripts\python.exe` en Windows PowerShell).

## Prerrequisitos

- Python 3.12+ con `uv` y venv con `requirements.txt` +
  `requirements-dev.txt` instalados (incluye `pytest-cov`, nuevo en este spec).
- Para pruebas de integración: PostgreSQL de `docker compose up db` (o el
  stack completo). El pipeline de graders no requiere contenedores.
- `GEMINI_API_KEY` opcional: sin ella el juez corre en modo simulado
  determinista (EV-11).

## 1. Suite de pruebas y cobertura (EV-01..EV-04)

```bash
.venv/bin/python -m pytest -q                                   # suite completa
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc \
    --cov-fail-under=80                                          # cobertura >= 80
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict  # Must cubiertos
```

**Resultado esperado**: suite verde; reporte de cobertura con ≥ 80 % de líneas
en `domain` + `application` de los seis contexts y lógica de negocio de
`financia_mcp`; `bdd-pytest-sync --strict` exit 0 (todo escenario Must con
prueba). Ver [plan.md](plan.md) §Summary y [spec.md](spec.md) US1.

## 2. Golden Dataset (EV-05, EV-06)

```bash
.venv/bin/python evals/graders/validador_dataset.py
```

**Resultado esperado**: exit 0 con resumen `tareas: >= 20, categorías: 4/4,
controles: 2`; exit 2 con archivo, campo y razón si hay criterios ambiguos o
trazabilidad rota. Esquema: [contracts/tarea-dorada.md](contracts/tarea-dorada.md).

## 3. Pipeline de graders (EV-07..EV-12)

```bash
.venv/bin/python evals/run_pipeline.py --juego-control        # solo T-CTRL-01/02
.venv/bin/python evals/run_pipeline.py --dataset               # corrida completa
```

**Resultado esperado**:
- `T-CTRL-01` (artefacto bueno): Pass en ambos graders.
- `T-CTRL-02` (prueba engañosa): Fail en el juez (aserciones vacías detectadas).
- Exit 0 solo si todo Pass; exit 1 con cualquier Fail; exit 2 si un grader no
  pudo ejecutarse (nunca Pass por omisión).
- Reporte JSON + Markdown en `evals/reports/` con la tasa de aprobación por
  tarea, grader y dimensión ([contracts/reporte.md](contracts/reporte.md)).

## 4. Calibración humano vs. juez (EV-09)

```bash
.venv/bin/python evals/calibracion/calibracion_juez.py
```

**Resultado esperado**: matriz de acuerdo sobre la muestra (≥ 10 artefactos)
en `evals/calibracion/calibracion.md`; Fall (exit 1) si el desacuerdo supera
el máximo aceptado de la rúbrica ([contracts/rubrica.md](contracts/rubrica.md)).

## 5. Verificación de bloqueo de integración (EV-12)

```bash
.venv/bin/python evals/run_pipeline.py --tarea T-CTRL-02; echo "exit=$?"
```

**Resultado esperado**: `exit=1`; un artefacto con veredicto Fail no es
integrable sin corrección o excepción documentada por el revisor humano.

## 6. Reproducibilidad sin claves (EV-11)

```bash
env -u GEMINI_API_KEY .venv/bin/python evals/run_pipeline.py --juego-control
```

**Resultado esperado**: exit 0 con `modo: simulado` en el reporte; dos
corridas consecutivas producen veredictos, calificaciones y tasas idénticos
(las salidas crudas solo difieren en tiempos de ejecución).

## 7. Auditoría de la constitución (antes de commit)

```bash
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write
.venv/bin/python skills/arch-guard/scripts/arch_guard.py
```

**Resultado esperado**: 0 errores en ambas auditorías; commit permitido.
