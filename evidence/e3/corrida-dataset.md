# Corrida del pipeline sobre el dataset completo (T032)

**Fecha**: 2026-12-15
**Comando**:

```bash
.venv/bin/python evals/run_pipeline.py --dataset
```

**Salida**: exit 0. 20 tareas evaluadas (18 del equipo + 2 de control):

- 19 PASS (todas las tareas del equipo en ambos graders + T-CTRL-01).
- 1 FAIL: `T-CTRL-02` (prueba engañosa deliberada; falla por diseño y valida
  al juez).
- **Tasa de aprobación del equipo: 1,00** (18/18 tareas, controles excluidos).
- Por dimensión de la rúbrica: `calidad_codigo` 1,00 · `legibilidad` 1,00 ·
  `cobertura_casos_borde` 1,00 · `pruebas_enganosas` 0,95 (el control Fall
  cuenta en el denominador).
- Cobertura de la suite en la misma corrida: **92,35 % ≥ 80 %** (EV-01).
- Verificación de repositorio (grader determinista): 7/7 pass — compilación,
  ruff, mypy, arch-guard, pytest+cobertura, bdd-pytest-sync --strict,
  validador de contratos/dataset.

Reporte completo: `evals/reports/corrida-2026-12-15-simulado.md` y `.json`.

## Reproducibilidad (EV-11)

Dos corridas consecutivas en modo simulado (`--salida /tmp/corrida-a` y
`/tmp/corrida-b`) producen veredictos, calificaciones y tasas **idénticos**
(comparación del JSON sin el campo `salida` de las verificaciones, que solo
difiere en tiempos de ejecución impresos por las herramientas). Ambas con
exit 0.
