# CI con GitHub Actions — grader determinista en cada push (EV-12)

**Fecha**: 2026-12-16
**Workflow**: [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)
**Corrida de verificación**: <https://github.com/ISIA-Grupo-3/Financ-IA/actions/runs/49682775081>
(commit `7c6e4a0`, rama `entregable-3`, conclusión **success** en 1 m 12 s)

## Qué ejecuta el workflow en cada push y pull request

Contra un PostgreSQL 16 con pgvector **fresco por corrida**
(`pgvector/pgvector:pg16` como service container):

1. Instalación reproducible: Python 3.12 + `uv` +
   `requirements.txt` + `requirements-dev.txt`.
2. **Trazabilidad de pruebas** (EV-02/EV-03):
   `scripts/verificar_trazabilidad_pruebas.py` — 0 huérfanas, 24/24 Must.
3. **Pipeline de evals** (`evals/run_pipeline.py --juego-control`), que
   ejecuta el grader determinista de repositorio completo:
   compilación, `ruff`, `mypy`, `arch-guard` (arquitectura por capas),
   auditoría de dependencias, `test-quality-guard`, `seg-code-audit`,
   suite con cobertura ≥ 80 % (189 pruebas), `bdd-pytest-sync --strict`,
   validación de contratos/dataset — más el juego de control
   (T-CTRL-01 Pass / T-CTRL-02 Fail). Todo en modo simulado, sin claves
   (EV-11).
4. Publica el reporte de la corrida (`evals/reports/`) como artifact.

## Verificación local del riesgo de CI

Antes de crear el workflow se validó que la suite pasa contra una base de
datos completamente fresca (sin seed ni corpus):

```bash
docker compose exec db psql -U financia -d financia \
  -c "CREATE DATABASE financia_ci;"
TEST_DATABASE_URL="postgresql+asyncpg://financia:change-me-local@localhost:5432/financia_ci" \
  .venv/bin/python -m pytest -q
# 189 passed, 1 skipped
```

Es el entorno exacto del service container: las pruebas de integración
crean su propio esquema.

## Lectura

Un push rojo (cobertura < 80 %, lint roto, escenario Must sin prueba,
dataset inválido, control del pipeline inesperado) **no se integra**: es la
implementación de "evaluar el código y las pruebas que produce la IA antes
de integrarlos al repositorio" (EV-12) como verificación continua.
