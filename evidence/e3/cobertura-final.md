# Cobertura final de la lógica de negocio (T016)

**Fecha**: 2026-12-15
**Comandos**:

```bash
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc
.venv/bin/python scripts/verificar_trazabilidad_pruebas.py
```

**Resultado**:

- Suite: **169 passed, 1 skipped** (LLM real: requiere `RUN_LLM_TESTS=1` y
  `GEMINI_API_KEY`), ~20 s.
- **Cobertura de líneas sobre la lógica de negocio: 92,35 %** (2091 stmts,
  160 miss) — umbral EV-01 de 80 % superado con margen; el comando falla
  (`--cov-fail-under=80`) si el umbral se pierde.
- Trazabilidad (EV-02/EV-03): 169/169 pruebas con `rf()/nfr()` válido,
  0 huérfanas, 0 referencias inválidas; 24/24 escenarios `Must` con prueba
  directa; brecha `Should` documentada en `brecha-bdd.md`.

## Evolución respecto de la línea base

| Métrica | Línea base (T004) | Final (T016) |
| :--- | ---: | ---: |
| Pruebas | 116 | 169 (+53) |
| Cobertura total | 85,73 % | **92,35 %** |
| `financia_mcp/cli.py` | 0,00 % | 97,14 % |
| `financia_mcp/tools/registrar_gasto.py` | 72,84 % | 93,83 % |
| `financia_mcp/tools/listar_gastos.py` | 77,14 % | 94,29 % |
| `asesoria_normativa/domain/documento_fuente.py` | 78,00 % | 95 %+ |
| `ejecucion_gastos/domain/soporte.py` | 79,00 % | 95 %+ |

Las 53 pruebas nuevas (unit de dominio + contrato MCP) fueron generadas con
IA en la sesión PL-15 de la bitácora, todas trazadas con `rf()/nfr()`.
