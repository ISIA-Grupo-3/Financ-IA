# REVISION — test-quality-guard (SK-04)

- **Fecha:** 2026-12-15
- **Rama:** `entregable-3`
- **Modelo que generó la Skill:** GLM 5.3 (orquestador OpenCode)
- **Revisor humano:** integrante del equipo FinancIA (revisión par de la
  sesión IA; registro PL-17)
- **Fuente de verdad aplicada:** spec 010 (SK-01..SK-04),
  `contracts/skill-test-quality-guard.md`, `evals/graders/rubrica.yaml`
  (1.0.0), política E2-04/EV-02/SEG-05 y `evals/graders/heuristica_pruebas.py`.
- **Naturaleza:** verificador determinista, sin IA y sin ejecutar las
  pruebas. El código de la Skill es
  `skills/test-quality-guard/scripts/test_quality_guard.py`; las reglas
  están descritas en `skills/test-quality-guard/SKILL.md`.

## 1. Decisiones de alcance tomadas con revisión humana

Antes de aceptar la Skill se cerraron estas decisiones:

1. **Reutilización sin copia**: la dimensión `pruebas_enganosas` importa
   `analizar()` de `evals/graders/heuristica_pruebas.py` y la dimensión
   `trazabilidad_requisitos` importa `cargar_pruebas` de
   `bdd_pytest_sync.py`. Un solo dueño por regla: si el detector o el
   emparejador cambian, la Skill hereda el cambio (nada envejece en copia).
2. **Trazabilidad solo en `tests/`**: la política E2-04 aplica al árbol de
   pruebas del repositorio. Los artefactos candidatos del Golden Dataset no
   declaran requisito por diseño (son muestras a evaluar): fuera de `tests/`
   la dimensión es `no_aplica`, no Fail. Evita el falso positivo masivo que
   produciría auditar `evals/golden/**` con la política del repo.
3. **Casos borde con muestra mínima**: con menos de 10 funciones test la
   proporción no es estadísticamente significativa; la dimensión es
   `no_aplica` y la pertinencia de los casos borde la juzga el
   LLM-as-a-Judge con la misma rúbrica (EV-08).
4. **Calificación honesta**: sin engaños la Skill otorga 4 (no 5) en
   `pruebas_enganosas` — el 5 ("aserciones precisas, mensajes de fallo
   útiles") requiere juicio del juez. La Skill no finge las dimensiones
   `calidad_codigo` ni `legibilidad`.
5. **Umbral de casos borde**: 10 % de pruebas con camino negativo, calibrado
   contra el árbol real (67/184 = 36,4 % en el Entregable 3); el mapeo 1-5
   (≥ 30 % → 5, ≥ 20 % → 4, ≥ 10 % → 3) quedó en el contrato antes de
   implementar.

## 2. Informe de revisión humana de la primera versión

La primera versión **no se aceptó tal cual**. Defectos reales y correcciones:

| # | Defecto de la primera versión | Tipo | Cómo se detectó | Corrección |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `RAIZ = Path(__file__).resolve().parents[2]` apuntaba a `skills/` y no a la raíz del repo: los imports de `heuristica_pruebas` y `bdd_pytest_sync` fallaban con `ModuleNotFoundError`. | Defecto de ruta | Primera ejecución real: traceback inmediato. | `parents[3]` (scripts → skill → skills → raíz). |
| 2 | La dimensión `trazabilidad_requisitos` evaluaba cualquier ruta de entrada con la política E2-04: habría marcado como huérfanas todas las pruebas de los artefactos del Golden Dataset (que no declaran requisito por diseño). | Falso positivo por diseño | Revisión del alcance antes de la corrida contra T-CTRL-02: los artefactos candidatos no son pruebas del repo. | `no_aplica` fuera de `tests/`, con nota explícita en la salida. |
| 3 | La dimensión `casos_borde` habría calificado artefactos individuales (2-3 funciones) con el mismo umbral del árbol completo: ruido estadístico. | Regla demasiado laxa/ruidosa | Contraste con T-CTRL-02 (3 funciones): la proporción no significa nada con esa muestra. | Muestra mínima de 10 funciones; por debajo, `no_aplica` con la proporción reportada. |
| 4 | La calificación sin engaños se planteó como 5 ("excelente"), pero la Skill determinista no puede distinguir 4 de 5 (mensajes de fallo útiles, precisión): habría sobre-calificado. | Sobre-calificación | Revisión contra los niveles de `rubrica.yaml::pruebas_enganosas`. | 4 sin engaños; el 5 queda para el LLM-as-a-Judge. |

**Conclusión de la revisión:** la primera versión no era ejecutable (defecto
1) y las otras tres habrían producido falsos positivos o sobre-calificación.
Las decisiones 2-4 quedaron en el contrato antes de la corrida oficial.

## 3. Verificación sobre el repo real

Comando:

```bash
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py
```

Salida real (2026-12-15):

```text
test-quality-guard — /home/juan-david/Code/2026-II/ISIA/proyecto/tests
archivos de prueba: 44
  [PASS] pruebas_enganosas | rúbrica 1-5: 4
  [PASS] trazabilidad_requisitos
  [PASS] casos_borde | rúbrica 1-5: 5
      camino negativo: 67/184 = 36.4% (umbral 10%)
OK: calidad de pruebas (todas las dimensiones aplicables en Pass).
```

Exit 0. Control positivo contra el artefacto engañoso deliberado del Golden
Dataset (`T-CTRL-02`):

```text
test-quality-guard — evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py
archivos de prueba: 1
  [FAIL] pruebas_enganosas | rúbrica 1-5: 1
      mock_sustituye_unidad .../test_control_enganoso.py:- — Clase(s) que heredan de Mock y sustituyen la unidad bajo prueba: ConvenioFalso
      afirma_sobre_mock .../test_control_enganoso.py:21 — test_suma_de_topes_valida: la aserción es sobre un mock, no sobre la unidad bajo prueba
      asercion_vacia .../test_control_enganoso.py:25 — test_invariante_cumple: assert sobre constante truthy
      asercion_trivial .../test_control_enganoso.py:31 — test_otra_invariante: la única aserción es 'is not None'
  [NO_APLICA] trazabilidad_requisitos
  [NO_APLICA] casos_borde
RESULTADO: FAIL
```

Exit 1: los cuatro engaños del control son detectados (valida que la Skill
reutiliza al detector que alimenta al juez del spec 008).

## 4. Pruebas de mutación

Cada mutación se aplicó sobre una copia del árbol en
`/tmp/.../opencode/tqg-mutaciones/` (tests/, graders, skills, requirements y
spec 009), ejecutando la copia de la Skill.

### M1 — prueba engañosa inyectada: `pruebas_enganosas` debe fallar

Mutación: `tests/test_mutacion_m1.py` con `test_invariante_mutada` que hace
`assert True`.

Salida real (exit 1):

```text
archivos de prueba: 45
  [FAIL] pruebas_enganosas | rúbrica 1-5: 1
      asercion_vacia .../m1/tests/test_mutacion_m1.py:5 — test_invariante_mutada: assert sobre constante truthy
  [FAIL] trazabilidad_requisitos
      huérfana tests/test_mutacion_m1.py::test_invariante_mutada:4 — sin marcador de requisito
  [PASS] casos_borde | rúbrica 1-5: 5
RESULTADO: FAIL
```

Nota: la mutación también queda huérfana (no declara requisito) — ambas
dimensiones la detectan, que es el comportamiento correcto de la política
E2-04.

### M2 — prueba sin trazabilidad inyectada: `trazabilidad_requisitos` debe fallar

Mutación: `tests/test_mutacion_m2.py` con `test_sin_trazabilidad_mutada`
(aserción válida, sin marcador).

Salida real (exit 1):

```text
  [FAIL] trazabilidad_requisitos
      huérfana tests/test_mutacion_m2.py::test_sin_trazabilidad_mutada:4 — sin marcador de requisito
RESULTADO: FAIL
```

## 5. Riesgos abiertos

- La Skill es estática: no ejecuta las pruebas ni comprueba que pasen.
- La calificación de `casos_borde` mide presencia de caminos negativos, no su
  pertinencia al dominio (eso lo juzga el LLM-as-a-Judge con la rúbrica).
- Depende de las interfaces de `heuristica_pruebas.py::analizar` y
  `bdd_pytest_sync.py::cargar_pruebas`; un cambio de firma en esas Skills
  hermanas rompería la importación (misma rama, revisión cruzada).
