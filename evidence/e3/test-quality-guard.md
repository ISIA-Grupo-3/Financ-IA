# Corrida oficial de la Skill `test-quality-guard` (SK-03)

- **Fecha**: 2026-12-15
- **Comando**: `.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py`
- **Skill**: `skills/test-quality-guard/` (spec 010, punto 4 del Entregable 3)
- **Regla**: E2-05 (evidencia con fecha, comando y salida)

## Salida real

```text
test-quality-guard — /home/juan-david/Code/2026-II/ISIA/proyecto/tests
archivos de prueba: 44
  [PASS] pruebas_enganosas | rúbrica 1-5: 4
  [PASS] trazabilidad_requisitos
  [PASS] casos_borde | rúbrica 1-5: 5
      camino negativo: 67/184 = 36.4% (umbral 10%)
OK: calidad de pruebas (todas las dimensiones aplicables en Pass).
```

Exit code: 0.

## Control positivo (T-CTRL-02, artefacto engañoso deliberado)

Comando: `.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py`

```text
test-quality-guard — evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py
archivos de prueba: 1
  [FAIL] pruebas_enganosas | rúbrica 1-5: 1
      mock_sustituye_unidad evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py:- — Clase(s) que heredan de Mock y sustituyen la unidad bajo prueba: ConvenioFalso
      afirma_sobre_mock evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py:21 — test_suma_de_topes_valida: la aserción es sobre un mock, no sobre la unidad bajo prueba
      asercion_vacia evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py:25 — test_invariante_cumple: assert sobre constante truthy
      asercion_trivial evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py:31 — test_otra_invariante: la única aserción es 'is not None'
  [NO_APLICA] trazabilidad_requisitos
      nota: la política E2-04 aplica al árbol de pruebas del repositorio (tests/); los artefactos candidatos del Golden Dataset no declaran requisito
  [NO_APLICA] casos_borde
      nota: muestra insuficiente (3 < 10 funciones test); la pertinencia de los casos borde la juzga el LLM-as-a-Judge
RESULTADO: FAIL
```

Exit code: 1 — los cuatro engaños del control son detectados.

## Lectura

- `pruebas_enganosas` PASS con calificación 4/5 (el 5 requiere juicio del LLM-as-a-Judge).
- `trazabilidad_requisitos` PASS: 0 huérfanas en `tests/` (184 funciones test en 44 archivos).
- `casos_borde` PASS con calificación 5/5: 67/184 = 36,4 % de pruebas con camino negativo (umbral 10 %).
- Mutaciones de regresión M1/M2 y revisión humana: `skills/test-quality-guard/REVISION.md`.
