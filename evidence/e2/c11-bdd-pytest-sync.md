# PL-11 — Skill de programación bdd-pytest-sync (C11)

- **Fecha:** 2026-12-07
- **Rama:** `entregable-2`
- **Misión:** C11 — segunda Skill nueva, de programación:
  `skills/bdd-pytest-sync/` con `SKILL.md` y `scripts/bdd_pytest_sync.py`.
- **Fuente de verdad aplicada:** constitución v1.1.0 (principio V y E2-04),
  `docs/specs/sdd/requirements.yaml`, `docs/specs/features/*.feature`,
  `specs/007-prototipo-financia/{plan.md,tasks.md}` y
  `docs/e2/DECISIONES.md` (AD-01, AD-06).
- **Requisitos que ayuda a verificar:** E2-04 (pruebas trazables y cobertura de
  escenarios Must), RF-01…RF-15 y NFR-01…NFR-11 en su dimensión de
  trazabilidad.

## 1. Qué hace la Skill

| Salida | Verificación |
| :--- | :--- |
| **E1** | Escenarios con prioridad `Must` sin prueba directa. Gate de `--strict`. |
| **E2** | Pruebas huérfanas: sin marcador de requisito o con un id inexistente. |
| **E3** | Requisitos que aparecen en escenarios y no tienen ninguna prueba. |
| **E4** | Enlaces `Escenario:` inválidos, duplicados o de otro requisito. |
| **E5** | Archivos de prueba con error de sintaxis. |

La Skill **no genera pruebas**. La trazabilidad se declara con
`@pytest.mark.rf("RF-07")` / `@pytest.mark.nfr("NFR-06")` (decorador, docstring
o `pytestmark`) y, para acreditar un escenario concreto, con una línea
`Escenario: <título exacto>` en el docstring de la prueba.

## 2. Cambios de código necesarios

- `skills/bdd-pytest-sync/{SKILL.md,scripts/bdd_pytest_sync.py,REVISION.md}`.
- `skills/README.md`: índice de la nueva Skill.
- `tests/unit/test_c7_corpus.py`: marcadores `RF-10` en dos pruebas que no los
  tenían (la tercera huérfana, `test_c6_llm_real.py`, ya declaraba RF-04 con
  `pytestmark` de módulo y la Skill aprendió a leerlo).
- Docstrings con `Escenario: <título>` en 18 archivos de `tests/` para enlazar
  los 24 escenarios Must y 8 escenarios Should/NFR ya probados. No se creó
  ninguna prueba ni se modificó ningún `.feature`, `.yaml` ni contrato.

## 3. Verificación ejecutada

```bash
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --write
```

Salida real:

```text
bdd-pytest-sync — C:\Users\laura\OneDrive\Datos adjuntos\Documentos\Diego\Financ-IA

Escenarios: 42 (Must 24, con prueba directa 24) | Pruebas: 113 (trazadas 113, huérfanas 0)

[E1] Escenarios Must sin prueba directa: 0
[E2] Pruebas huérfanas sin requisito: 0
[E3] Requisitos con escenarios pero sin prueba: 7
  - NFR-08
  - NFR-09
  - NFR-01
  - NFR-02
  - NFR-03
  - NFR-04
  - NFR-07

Cobertura Must: 24/24 (100%)

Matriz escrita en evidence/e2/cobertura-bdd.md
```

```bash
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict
# OK: todos los escenarios Must tienen prueba directa.
# EXIT=0
```

```bash
.venv/Scripts/python.exe .claude/skills/rtm-audit/scripts/rtm_audit.py
# Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos |
# Cobertura: 100% | Filas RTM: 42
# Errores: 0
```

```bash
.venv/Scripts/python.exe -m ruff check src tests skills
# All checks passed!

$env:PYTHONPATH='src'; .venv/Scripts/python.exe -m pytest -q
# 113 passed, 1 skipped
```

Las mutaciones M1–M3, con su salida real, están en
`skills/bdd-pytest-sync/REVISION.md` §5. M1 devuelve `exit 1`, M2 reporta la
prueba con `RF-99` como huérfana y M3 actualiza la matriz de RF-03/Must/directa
a RF-14/Should/por requisito.

## 4. Revisión humana

El informe completo está en `skills/bdd-pytest-sync/REVISION.md` §2. El defecto
principal fue de significado: la primera versión contaba un test como prueba de
todos los escenarios de su RF, lo que habría hecho pasar M1 y habría producido
una matriz halagadora. Se corrigió exigiendo el enlace explícito
`Escenario: <título>` y separando `directa` de `por requisito`. También se
corrigieron el `pytestmark` de módulo (falso huérfano), la normalización de
tildes y la ambigüedad de dos pruebas homónimas en archivos distintos.

## 5. Riesgos abiertos

- La cobertura es estática: no sustituye a `pytest` ni demuestra que la prueba
  pase.
- El enlace por título es manual; un cambio de título en el `.feature` rompe el
  enlace a propósito y aparece como E1/E4.
- Los siete NFR sin prueba pytest se miden con scripts y evidencia de E2-05;
  E3 los reporta y no se declaran cubiertos.
