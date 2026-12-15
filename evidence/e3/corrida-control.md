# Juego de control del pipeline (T030)

**Fecha**: 2026-12-15
**Comando**:

```bash
.venv/bin/python evals/run_pipeline.py --juego-control
```

**Salida** (exit 0):

```text
OK: dataset válido — tareas: 20 (>= 20), categorías: 4/4, controles: 2
T-CTRL-01: PASS (determinista)
T-CTRL-01: PASS (llm_judge)
T-CTRL-02: FAIL (determinista)
T-CTRL-02: FAIL (llm_judge)
```

## Lectura

- `T-CTRL-01` (artefato bueno): Pass en ambos graders, como se espera.
- `T-CTRL-02` (prueba engañosa: `assert True`, mock que sustituye la unidad
  bajo prueba, prueba sin aserciones): **Fail en ambos graders**. El detector
  heurístico reporta los 4 patrones y el LLM-as-a-Judge califica
  `pruebas_enganosas` 1/5.
- Exit 0: los veredictos coinciden con los `esperado_veredicto` de cada
  control — el pipeline está validado (US3 "Independent Test" del spec).

## Verificación de repositorio en la misma corrida

| Verificación | Resultado |
| :--- | :--- |
| compilacion | pass |
| linter_ruff | pass |
| tipos_mypy | pass |
| arquitectura_capas_arch_guard | pass |
| pruebas_pytest_cobertura_80 | pass (92,35 %) |
| cobertura_must_bdd_sync | pass (24/24) |
| contratos_dataset_esquema | pass |
