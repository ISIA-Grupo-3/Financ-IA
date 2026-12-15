# Brecha BDD — escenarios sin prueba directa (T013)

**Fecha**: 2026-12-15
**Comando**:

```bash
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --json
```

## Resultado

- **EV-03**: 24/24 escenarios `Must` con prueba directa (100 %). ✓
- **EV-02**: 169/169 pruebas trazadas con `rf()/nfr()`; 0 huérfanas. ✓
- Escenarios sin prueba directa: **10**, todos de NFR. Ningún escenario de RF
  queda sin prueba directa.

## Escenarios sin prueba directa y cómo se verifican (E2-05)

| Escenario | Requisito | Verificación reproducible |
| :--- | :--- | :--- |
| `nfr_calidad_ia.feature:8` | NFR-08 | Script de exactitud de extracción (`scripts/medir_nfr_e3.py`) |
| `nfr_calidad_ia.feature:15` | NFR-09 | Script de calidad RAG (`scripts/medir_nfr_e3.py`) |
| `nfr_calidad_ia.feature:22` | NFR-09 | Script de SinFundamento fuera del corpus |
| `nfr_rendimiento.feature:8` | NFR-01 | `scripts/load_test.py` (k6, 20 RPS, 10 min) |
| `nfr_rendimiento.feature:15` | NFR-02 | `scripts/assistant_latency.py` |
| `nfr_rendimiento.feature:23` | NFR-03 | Script de latencia de extracción |
| `nfr_rendimiento.feature:30` | NFR-04 | Carga combinada API + asistente |
| `nfr_resiliencia.feature:8` | NFR-05 | Monitor sintético (medición operativa) |
| `nfr_resiliencia.feature:31` | NFR-07 | Simulacro de restauración (medición operativa) |
| `nfr_seguridad.feature:15` | NFR-10 | Suite de aislamiento (pytest) + configuración TLS/AES |

NFR-06 y NFR-11 sí tienen pruebas automatizadas directas
(`tests/resilience/`, `tests/concurrency/`). NFR-05 y NFR-07 son mediciones
operativas de ventana mensual: en el piloto se declaran "no medidos" en la
corrida del Entregable 3 (regla del reporte: un NFR sin medición no se declara
cumplido).
