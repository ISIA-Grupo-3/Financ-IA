# Cobertura — línea base (T004)

**Fecha**: 2026-12-15
**Comando**:

```bash
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc
```

**Resultado**: 116 passed, 1 skipped (LLM real: requiere `RUN_LLM_TESTS=1` y
`GEMINI_API_KEY`), 597 warnings, 22.32 s.

**Cobertura total sobre lógica de negocio (domain + application + financia_mcp)**:
**85.73 %** (2089 stmts, 298 miss) — ya supera el umbral EV-01 de 80 %.

## Brechas por debajo del 80 % o cercanas (insumo de T006–T012)

| Paquete | Cobertura | Líneas faltantes |
| :--- | ---: | :--- |
| `financia_mcp/cli.py` | 0.00 % | 70 (entrypoint stdio/HTTP del servidor MCP) |
| `financia_mcp/client.py` | 71.43 % | 50-64, 83 |
| `financia_mcp/tools/registrar_gasto.py` | 72.84 % | 65-66, 73, 85-87, 139, 166, 188-197, 218-229, 244, 253-254 |
| `financia_mcp/tools/listar_gastos.py` | 77.14 % | 49, 51, 53, 55, 57, 65, 75-76 |
| `asesoria_normativa/domain/documento_fuente.py` | 78.00 % | 12 líneas |
| `ejecucion_gastos/domain/soporte.py` | 79.00 % | 7 líneas |
| `gestion_fondos/application/registrar_donante.py` | 81.00 % | 4 líneas |
| `identidad_auditoria/domain/usuario.py` | 81.48 % | 37-41 |

Resto de módulos de negocio ≥ 83 %. El objetivo de US1 es consolidar ≥ 80 %
total (cumplido en línea base) y subir los módulos más débiles con pruebas
unitarias trazadas.
