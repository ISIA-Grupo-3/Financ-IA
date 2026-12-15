# Skills del proyecto

Directorio reservado para skills de dominio del prototipo. Las skills de
gobernanza (`ddd-bdd-impact`, `rtm-audit`) viven en `.claude/skills/`.

- `arch-guard/` — guardián determinista de arquitectura (reglas B1–B6).
  Ejecutar: `.venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py`.
- `bdd-pytest-sync/` — cobertura escenario Gherkin → prueba pytest y gate de
  escenarios Must (E2-04). Ejecutar:
  `.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict`.
- `test-quality-guard/` — **Entregable 3 (punto 4)**: calidad de las pruebas
  generadas por IA con la rúbrica del spec 008 — detección de engaños
  (reutiliza `evals/graders/heuristica_pruebas.py`), trazabilidad
  `rf()/nfr()/seg()` y casos borde; veredicto Pass/Fail por dimensión.
  Ejecutar:
  `.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py`.
- `seg-code-audit/` — **Entregable 3 (punto 4)**: auditoría de seguridad del
  código generado por IA — batería `tests/security` (spec 009), auditoría de
  dependencias (offline por defecto) y barrido de secretos del árbol
  versionado. Ejecutar:
  `.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py`.

Cada skill de `skills/` registra la revisión humana de su primera versión en
`REVISION.md` (decisiones de alcance, defectos, mutaciones de regresión).
Las dos skills del punto 4 se integran al grader determinista
(`evals/graders/grader_determinista.py --repo`) como verificaciones del repo.
