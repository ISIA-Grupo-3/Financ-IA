# BDD-Pytest-Sync — línea base (T005)

**Fecha**: 2026-12-15
**Comando**:

```bash
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict
```

**Salida**:

```text
Escenarios: 42 (Must 24, con prueba directa 24) | Pruebas: 116 (trazadas 116, huérfanas 0)
[E1] Escenarios Must sin prueba directa: 0
[E2] Pruebas huérfanas sin requisito: 0
[E3] Requisitos con escenarios pero sin prueba: 7 (NFR-08, NFR-09, NFR-01, NFR-02, NFR-03, NFR-04, NFR-07)
Cobertura Must: 24/24 (100%)
OK: todos los escenarios Must tienen prueba directa.  (exit 0)
```

## Lectura

- **EV-02**: 116/116 pruebas trazadas con `rf()/nfr()`; 0 huérfanas. ✓
- **EV-03**: 24/24 escenarios `Must` con prueba directa. ✓
- **Brecha `Should`**: 18 escenarios (42 − 24) sin prueba directa; se reporta
  en `evidence/e3/brecha-bdd.md` (T013) sin bloquear commit (E2-04 exige Must).
- **[E3] NFR sin prueba pytest**: NFR-01..04, NFR-07..09 se verifican por
  medición reproducible con scripts versionados (regla E2-05), no por pruebas
  unitarias; la corrida de medición del Entregable 3 queda en
  `evidence/e3/` vía `scripts/medir_nfr_e3.py` (T015, EV-04).
