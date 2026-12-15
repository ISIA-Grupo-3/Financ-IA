# Contrato: Skill `test-quality-guard` (SK-01..SK-04)

**Spec**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) §1.1

## Propósito

Evaluar deterministamente la calidad de las **pruebas generadas por IA** con
la rúbrica del spec 008: detección de engaños, trazabilidad a requisitos y
cobertura de casos borde. Es la Skill de "generación de pruebas de casos
borde y evaluación de calidad con rúbricas" del punto 4 del curso.

## Entrada

- Por defecto: `tests/` (todo `test_*.py` del árbol).
- Argumento posicional opcional: archivo `.py` o directorio (p. ej. un
  artefacto del Golden Dataset como
  `evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py`).

## Dimensiones y reglas

| Dimensión | Regla (Fail si...) | Fuente reutilizada | Escala |
| :--- | :--- | :--- | :--- |
| `pruebas_enganosas` | algún archivo tiene un hallazgo del detector (aserción vacía/trivial, sin aserciones, mock que sustituye la unidad, afirma sobre mock, aserción tragada). | `evals/graders/heuristica_pruebas.py::analizar` (import, sin copia). | 1-5 según `rubrica.yaml::pruebas_enganosas`: 1 = engaño detectado; 5 = aserciones precisas sin mocks innecesarios. |
| `trazabilidad_requisitos` | alguna prueba `test_*` queda sin `rf()/nfr()/seg()` (decorador, docstring o `pytestmark`) o con id inválido. | `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py::cargar_pruebas` (import, sin copia). Política E2-04/EV-02/SEG-05. | Binaria (Pass/Fail), sin calificación: la política es bloqueante, no gradual. |
| `casos_borde` | la proporción de pruebas con camino negativo (`pytest.raises`) del árbol queda por debajo del umbral del contrato. | Heurística AST propia documentada. | 1-5 según `rubrica.yaml::cobertura_casos_borde`, mapeada por proporción: ≥ 0,30 → 5; ≥ 0,20 → 4; ≥ 0,10 → 3; > 0 → 2; 0 → 1. Umbral Pass: proporción ≥ 0,10. |

**Declaración de límites**: la heurística `casos_borde` mide presencia de
caminos negativos y parametrizaciones, no su pertinencia al dominio; esa
parte la juzga el LLM-as-a-Judge con la misma rúbrica (EV-08). Las
dimensiones `calidad_codigo` y `legibilidad` NO las emite esta Skill.

**Excepciones legítimas** (no son hallazgos):

- `pytest.raises`/`warns` como aserción (corrección del falso positivo de
  PL-15, ya en el detector).
- Helpers `_x` y fixtures: la Skill solo evalúa funciones `test_*`.
- Archivos sin funciones `test_*`: se listan como "sin pruebas" y no fallan.

## Uso

```bash
# Auditoría del árbol de pruebas (por defecto tests/):
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py

# Un artefacto concreto (p. ej. el control engañoso del Golden Dataset):
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py \
  evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py

# Salida JSON para CI:
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py --json
```

## Salida

- Legible: por dimensión, `PASS`/`FAIL` + calificación (donde aplique) +
  hallazgos `archivo:línea detalle`; resumen final.
- `--json`: `{ "raiz", "archivos", "funciones_test", "dimensiones": [
  {nombre, veredicto, calificacion, hallazgos} ], "resultado", "fecha" }`.
- Evidencia de la corrida oficial: `evidence/e3/test-quality-guard.md`
  (fecha, comando, salida — regla E2-05).

## Códigos de salida

| Código | Condición |
| :--- | :--- |
| `0` | Las tres dimensiones en Pass. |
| `1` | Alguna dimensión en Fail. |
| `2` | La ruta no existe, un archivo no se puede analizar (error) o falta una dependencia importada. Nunca Pass por omisión. |

## Mutaciones de regresión (REVISION.md)

- **M1**: inyectar en una copia una prueba con `assert True` → dimensión
  `pruebas_enganosas` Fail, exit 1.
- **M2**: inyectar en una copia una `test_*` sin marcador de requisito →
  dimensión `trazabilidad_requisitos` Fail, exit 1.
- **M3 (control positivo)**: T-CTRL-02 del Golden Dataset debe ser detectado
  como engañoso.

## Límites conocidos

- Estática: no ejecuta las pruebas (eso es `pytest`/grader).
- La calificación de `casos_borde` es un proxy determinista, no un juicio de
  pertinencia; el juez conserva la dimensión completa.
- Depende de las interfaces estables de `heuristica_pruebas.py` y
  `bdd_pytest_sync.py` (misma rama, mismo dueño).
