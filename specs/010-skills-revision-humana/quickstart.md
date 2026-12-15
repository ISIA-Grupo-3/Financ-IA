# Quickstart: Skills de verificación y revisión humana (Entregable 3, punto 4)

**Spec**: [spec.md](spec.md) | **Rama**: `entregable-3`

## 1. Skill `test-quality-guard` — calidad de pruebas IA (SK-01..SK-04)

```bash
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py
```

**Esperado**: las tres dimensiones en `PASS` sobre `tests/`
(`pruebas_enganosas`, `trazabilidad_requisitos`, `casos_borde`) y
`OK: calidad de pruebas` con exit 0. Tarda < 10 s. Con un artefacto
engañoso:

```bash
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py \
  evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py
```

**Esperado**: `pruebas_enganosas: FAIL` (control positivo) y exit 1.

## 2. Skill `seg-code-audit` — auditoría de seguridad (SK-05..SK-08)

```bash
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py
```

**Esperado**: `bateria_seguridad: PASS` (20 pruebas), `dependencias: PASS`
(modo snapshot, fecha de corte declarada) y `secretos: PASS` (0 hallazgos),
con exit 0. Tarda ~1 min (domina la batería). Con red, `--online` usa
pip-audit para CVEs.

## 3. Informe de revisión humana (SK-09, SK-10)

`docs/e3/informe-revision-humana.md` — tabla defecto → dónde se detectó →
quién/cómo se corrigió → evidencia, con los materiales reales de PL-15/PL-16.

## 4. Integración al grader (SK-11, SK-12)

```bash
.venv/bin/python evals/graders/grader_determinista.py --repo
```

**Esperado**: `REPO: PASS` con las verificaciones nuevas
`calidad_pruebas_test_quality_guard` y `auditoria_seguridad_seg_code_audit`
en `[pass]`, además de las 8 existentes.

## 5. Gates de commit (sin cambios + 2 Skills)

```bash
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc
ruff check src tests
.venv/bin/python -m mypy --no-incremental
.venv/bin/python skills/arch-guard/scripts/arch_guard.py
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write
.venv/bin/python evals/graders/grader_determinista.py --repo
```

## 6. Evidencia

- `evidence/e3/test-quality-guard.md` — corrida oficial de la Skill 1.
- `evidence/e3/seg-code-audit.md` — corrida oficial de la Skill 2.
- `skills/{test-quality-guard,seg-code-audit}/REVISION.md` — revisión
  humana y mutaciones de regresión.
