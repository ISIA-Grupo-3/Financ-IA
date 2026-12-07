# Skills del proyecto

Directorio reservado para skills de dominio del prototipo. Las skills de
gobernanza (`ddd-bdd-impact`, `rtm-audit`) viven en `.claude/skills/`.

- `arch-guard/` — guardián determinista de arquitectura (reglas B1–B6).
  Ejecutar: `.venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py`.
- `bdd-pytest-sync/` — cobertura escenario Gherkin → prueba pytest y gate de
  escenarios Must (E2-04). Ejecutar:
  `.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict`.
