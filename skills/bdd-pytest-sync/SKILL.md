---
name: bdd-pytest-sync
description: >
  Auditor determinista de la cobertura entre los escenarios Gherkin de
  docs/specs/features/*.feature y las pruebas pytest de tests/. Exige que cada
  escenario Must tenga al menos una prueba directa, reporta pruebas huérfanas y
  requisitos con escenarios sin prueba, y regenera la matriz
  evidence/e2/cobertura-bdd.md. No usa IA ni genera pruebas. Ejecutar:
  .venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --write
---

# bdd-pytest-sync — Cobertura BDD → pytest

Verificador determinista y externo al modelo que escribió las pruebas. Mide la
trazabilidad que exige **E2-04** de la constitución: toda prueba declara el
RF/NFR que verifica y todo escenario `Must` tiene al menos una prueba. La Skill
**no genera pruebas**; solo mide y exige.

## Cuándo usarlo

- Antes de cada commit que toque `tests/` o `docs/specs/features/`.
- Al cerrar una misión que añada escenarios o pruebas.
- En CI, junto con `pytest`, `rtm-audit` y `arch-guard`.
- Antes del informe del Entregable 2, para citar la matriz escenario → prueba.

## Entrada

- `docs/specs/features/*.feature` (escenarios, etiquetas `@RF-xx`, `@NFR-xx`,
  `@agg:` y `@bc:`).
- `docs/specs/sdd/requirements.yaml` (existencia y prioridad de los requisitos;
  solo los RF declaran `prioridad`).
- `tests/**/test_*.py` (funciones `test_*`, incluidos métodos de clases
  `Test*`).
- `pyproject.toml` (marcadores `rf` y `nfr` registrados).

## Contrato de trazabilidad

1. **Requisito.** La prueba declara su RF/NFR con
   `@pytest.mark.rf("RF-07")` / `@pytest.mark.nfr("NFR-06")` como decorador, o
   con el mismo texto en el docstring. También se acepta `pytestmark` de módulo
   o de clase, que pytest aplica a todas sus pruebas.
2. **Escenario.** Para acreditar un escenario concreto, el docstring de la
   prueba incluye una línea `Escenario: <título exacto del .feature>`. La
   comparación ignora tildes, mayúsculas y espacios repetidos.
3. **Cobertura.**
   - `directa`: hay una prueba cuyo requisito coincide con el del escenario y
     cuyo docstring nombra ese escenario.
   - `por requisito`: hay pruebas del requisito, pero ninguna nombra el
     escenario. No cuenta como prueba directa para `--strict`.
   - `sin prueba`: no hay ninguna prueba que declare el requisito.
4. La Skill no deduce el escenario a partir del nombre de la función ni del
   contenido de los pasos: eso produciría emparejamientos inventados. Si falta
   la línea `Escenario:`, la cobertura es solo por requisito.

## Qué reporta

| Salida | Significado |
| :--- | :--- |
| **E1** | Escenarios `Must` sin prueba directa. Es el gate de `--strict`. |
| **E2** | Pruebas huérfanas: sin marcador de requisito o con un id inexistente (por ejemplo `RF-99`). |
| **E3** | Requisitos que aparecen en escenarios pero no tienen ninguna prueba que los declare. |
| **E4** | Referencias `Escenario:` que no existen, están duplicadas o no pertenecen al requisito declarado por la prueba. |
| **E5** | Archivos de prueba que no se pueden analizar (error de sintaxis). |

## Uso

```bash
# Reporte legible:
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py

# Regenerar la matriz de evidencia:
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --write

# Gate de commit: exit 1 si un escenario Must no tiene prueba directa:
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict

# Salida JSON para CI:
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --json

# Auditar una copia (mutaciones M1–M3 de REVISION.md):
.venv/Scripts/python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --root /ruta/a/copia --write
```

En Linux/macOS el intérprete es `.venv/bin/python`.

## Salida

- Texto con E1–E5, el total de escenarios y pruebas y la cobertura Must.
- `--json`: objeto con `raiz`, `estadisticas`, `escenarios`,
  `escenarios_must_sin_prueba`, `pruebas_huerfanas`,
  `requisitos_sin_prueba`, `referencias_invalidas` y `errores_sintaxis`.
- `--write`: `evidence/e2/cobertura-bdd.md` con la matriz escenario → prueba,
  los totales y las brechas.

## Códigos de salida

| Código | Condición |
| :--- | :--- |
| `0` | Sin brechas Must (y sin errores de sintaxis). |
| `1` | `--strict` y al menos un escenario `Must` sin prueba directa. |
| `2` | Falta `requirements.yaml`, `features/` o `tests/`, o un archivo de prueba no se puede analizar. |

## Límites conocidos

- La cobertura es estática: no ejecuta pytest ni comprueba que la prueba pase.
  Para eso está `pytest`; esta Skill verifica la declaración de trazabilidad.
- Una prueba puede acreditar varios escenarios con varias líneas `Escenario:`.
- La Skill no mide NFR: los umbrales de latencia, disponibilidad o exactitud se
  miden con scripts versionados en `scripts/` (E2-05). Si un NFR no tiene prueba
  pytest, aparece en E3 y no bloquea `--strict` porque los NFR no declaran
  `prioridad: Must` en `requirements.yaml`.
- No interpreta `Antecedentes`, `Esquema del escenario` ni tablas de ejemplo;
  solo extrae el título del escenario y sus etiquetas.

## Evidencia

La matriz versionada está en `evidence/e2/cobertura-bdd.md`. Las pruebas de
mutación M1–M3 y el informe de revisión humana están en
`skills/bdd-pytest-sync/REVISION.md`.
