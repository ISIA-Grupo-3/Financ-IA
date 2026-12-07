# REVISION — bdd-pytest-sync (C11)

- **Fecha:** 2026-12-07
- **Rama:** `entregable-2`
- **Modelo que generó la Skill:** DeepSeek V4.1 Flash 1017
- **Revisor humano:** integrante del equipo FinancIA (revisión par de la
  sesión IA)
- **Fuente de verdad aplicada:** constitución v1.1.0 (principio V y regla
  E2-04), `docs/specs/sdd/{domain-model,requirements}.yaml`,
  `docs/specs/features/*.feature`, `specs/007-prototipo-financia/plan.md` y
  `docs/e2/DECISIONES.md` (AD-01, AD-06).
- **Naturaleza:** verificador determinista, sin LLM y sin ejecutar pytest. El
  código es `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py`; las reglas
  están en `skills/bdd-pytest-sync/SKILL.md`.

## 1. Decisiones de alcance tomadas con revisión humana

1. **La cobertura debe ser por escenario, no solo por requisito.** E2-04 exige
   «todo escenario Gherkin cuyo requisito tenga prioridad Must MUST tener al
   menos una prueba automatizada asociada». Un test que solo declara `RF-07` no
   demuestra qué escenario de RF-07 ejecuta. Se adoptó una línea
   `Escenario: <título exacto>` en el docstring de la prueba como enlace
   explícito y revisable. No es un requisito nuevo: es el metadato de
   trazabilidad que hace verificable E2-04.
2. **El marcador de requisito sigue siendo obligatorio.** El enlace de
   escenario no sustituye a `@pytest.mark.rf/@pytest.mark.nfr`; una prueba sin
   marcador válido es huérfana aunque nombre un escenario.
3. **`--strict` solo bloquea por escenarios Must.** Es lo que pide la misión.
   Las pruebas huérfanas y los requisitos sin prueba se reportan (E2/E3) y
   deben ser cero en el repositorio, pero no cambian el código de salida salvo
   error de lectura. Los NFR no declaran `prioridad` en `requirements.yaml`, así
   que no se inventó una prioridad Must para ellos.
4. **No se modificó ningún `.feature`.** Los 24 escenarios Must se enlazaron
   añadiendo metadatos a pruebas existentes; no se creó ninguna prueba nueva y
   no se tocó `docs/specs/sdd/*.yaml`.

## 2. Informe de revisión humana de la primera versión

La primera versión **no se aceptó tal cual**. Estos son los defectos reales y
las correcciones:

| # | Defecto de la primera versión | Tipo | Cómo se detectó | Corrección |
| :--- | :--- | :--- | :--- | :--- |
| 1 | La primera idea emparejaba un test con **todos** los escenarios de su RF. Así, un escenario Must quedaba «cubierto» con cualquier test del requisito, aunque ninguna prueba lo ejecutara; M1 (borrar un test) no habría fallado. | Asociación inventada | Revisión del significado de E2-04 antes de escribir el reporte: la regla habla de escenario, no de requisito. | Se exigió un enlace explícito `Escenario:` en el docstring. La cobertura por requisito se conserva solo como diagnóstico, nunca como prueba directa. |
| 2 | Se consideró inferir el escenario por similitud entre el nombre de la función (`test_rf07_sobre_ejecucion...`) y el título («Bloquear la sobre-ejecución...»). Ese emparejamiento es heurístico y puede asignar la prueba equivocada cuando un RF tiene dos escenarios parecidos. | Emparejamiento inventado | Prueba manual con RF-07: «sobre-ejecución» y «fuera de vigencia» comparten vocabulario de Convenio; la similitud no distingue la intención. | Se descartó la similitud. El enlace es una cadena exacta normalizada (tildes, mayúsculas y espacios), revisable en el diff. |
| 3 | El primer escáner no leía `pytestmark` de módulo. `tests/integration/test_c6_llm_real.py` declara `pytest.mark.rf("RF-04")` a nivel de módulo y se reportó como huérfano. | Falso positivo | Primera ejecución real: 3 huérfanas, una de ellas con RF-04 en `pytestmark`. | Se añadió la lectura de `pytestmark` de módulo y de clase, que pytest aplica a todas sus pruebas. |
| 4 | La comparación de títulos era sensible a tildes. Un docstring sin tilde no habría enlazado con el `.feature`, y el fallo se habría visto como «escenario sin prueba» en vez de error de emparejamiento. | Falso negativo silencioso | Prueba con «sobre-ejecución» y «sobre-ejecucion». | Se normaliza con NFKD, se eliminan diacríticos y se colapsan espacios. |
| 5 | La matriz mostraba solo el nombre de la función. Dos pruebas de archivos distintos con el mismo nombre (`test_rf14_anulacion_con_motivo_libera_saldo` en unit e integration) aparecían como una sola. | Evidencia ambigua | Lectura de la matriz M3: la fila repetía el mismo nombre y no permitía auditar cuál archivo aportaba la cobertura. | La matriz usa el id completo `tests/...::test_...`; el JSON ya lo usaba. |
| 6 | El primer borrador del script no importaba `ast`, por lo que fallaba al arrancar. | Error de ejecución | Primera invocación. | Se añadió `import ast`; `ruff` y la ejecución real lo confirman. |

**Conclusión de la revisión:** el riesgo principal no era técnico sino de
significado: contar como «prueba del escenario» lo que solo era «prueba del
requisito» habría producido una matriz halagadora y falsa. La versión aceptada
exige un enlace explícito, distingue `directa` de `por requisito` y demuestra
con M1 que el gate falla cuando se elimina la prueba del escenario.

## 3. Enlaces añadidos a las pruebas (sin tocar `.feature`)

Se añadieron 24 enlaces directos para los 24 escenarios Must y 8 enlaces para
escenarios Should/NFR que ya tenían prueba. Las pruebas con requisito pero sin
enlace quedan como `por requisito`; no se les atribuyó un escenario por
conveniencia.

Archivos tocados solo con docstrings y marcadores:

- `tests/integration/test_c5_donantes_convenios.py`
- `tests/unit/test_rf01_nit.py`
- `tests/integration/test_c6_soportes_propuesta.py`
- `tests/integration/test_c5_confirmacion.py`
- `tests/integration/test_c5_invariantes.py`
- `tests/unit/test_c6_simulated_llm.py`
- `tests/integration/test_c7_endpoint.py`
- `tests/integration/test_c7_rag.py`
- `tests/integration/test_c7_versionado.py`
- `tests/contract/test_c8_mcp_tools.py`
- `tests/integration/test_c5_auditoria_isolation.py`
- `tests/integration/test_c8_informes.py`
- `tests/unit/test_rf11_informe.py`
- `tests/unit/test_rf14_anulacion.py`
- `tests/resilience/test_nfr06_llm.py`
- `tests/unit/test_c8_flujo.py`
- `tests/concurrency/test_nfr11_confirmaciones.py`
- `tests/unit/test_c7_corpus.py` (marcador `RF-10` en dos pruebas)

## 4. Verificación sobre el repo real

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
```

Salida real (`exit 0`):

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

OK: todos los escenarios Must tienen prueba directa.
```

Los siete requisitos sin prueba son NFR de latencia, disponibilidad,
recuperación y calidad de IA, que se miden con scripts y evidencia de E2-05, no
con pruebas unitarias. Se reportan sin inventarles una prueba pytest.

## 5. Pruebas de mutación

Cada mutación se aplicó sobre una copia limpia en
`C:\Users\laura\AppData\Local\Temp\opencode\bdd-pytest-sync-mutaciones\`. La
Skill se ejecutó con `--root` apuntando a la copia. Los comandos usaron
`.venv/Scripts/python.exe` y `PYTHONIOENCODING=utf-8`.

### M1 — borrar la prueba de un escenario Must: `--strict` debe fallar

Mutación: se eliminó la función `test_rf03_soporte_pdf_crea_gasto_propuesto`
del archivo de integración de soportes. Es la única prueba enlazada al
escenario «Cargar soporte PDF y crear gasto Propuesto».

Salida real (`exit 1`):

```text
bdd-pytest-sync — C:\Users\laura\AppData\Local\Temp\opencode\bdd-pytest-sync-mutaciones\m1

Escenarios: 42 (Must 24, con prueba directa 23) | Pruebas: 112 (trazadas 112, huérfanas 0)

[E1] Escenarios Must sin prueba directa: 1
  - registro_gastos.feature:8 [RF-03] Cargar soporte PDF y crear gasto Propuesto (por requisito)
[E2] Pruebas huérfanas sin requisito: 0
[E3] Requisitos con escenarios pero sin prueba: 7
  - NFR-08
  - NFR-09
  - NFR-01
  - NFR-02
  - NFR-03
  - NFR-04
  - NFR-07

Cobertura Must: 23/24 (96%)

FALLO: hay escenarios Must sin prueba directa.
```

### M2 — prueba con un RF inexistente: debe reportarse como huérfana

Mutación: se añadió `tests/unit/test_m2_huerfana.py` con
`@pytest.mark.rf("RF-99")` y una función `test_m2_requisito_inexistente`.

Salida real (`exit 0`, porque no se usó `--strict`):

```text
bdd-pytest-sync — C:\Users\laura\AppData\Local\Temp\opencode\bdd-pytest-sync-mutaciones\m2

Escenarios: 42 (Must 24, con prueba directa 24) | Pruebas: 114 (trazadas 113, huérfanas 1)

[E1] Escenarios Must sin prueba directa: 0
[E2] Pruebas huérfanas sin requisito: 1
  - tests/unit/test_m2_huerfana.py::test_m2_requisito_inexistente (requisito inexistente: RF-99)
[E3] Requisitos con escenarios pero sin prueba: 7
  - NFR-08
  - NFR-09
  - NFR-01
  - NFR-02
  - NFR-03
  - NFR-04
  - NFR-07

Cobertura Must: 24/24 (100%)
```

### M3 — cambiar la etiqueta de un escenario: la matriz debe actualizarse

Mutación: en la copia se cambió `@RF-03` por `@RF-14` en el escenario «Cargar
soporte PDF y crear gasto Propuesto». `@agg:Gasto` y `@bc:EjecucionGastos`
siguen siendo válidos para RF-14, así que la mutación no altera otras reglas.

Salida real (`exit 0`):

```text
bdd-pytest-sync — C:\Users\laura\AppData\Local\Temp\opencode\bdd-pytest-sync-mutaciones\m3

Escenarios: 42 (Must 23, con prueba directa 23) | Pruebas: 113 (trazadas 113, huérfanas 0)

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
[E4] Referencias de escenario inválidas: 1
  - tests/integration/test_c6_soportes_propuesta.py::test_rf03_soporte_pdf_crea_gasto_propuesto: Cargar soporte PDF y crear gasto Propuesto (el escenario no pertenece al requisito declarado)

Cobertura Must: 23/23 (100%)

Matriz escrita en evidence/e2/cobertura-bdd.md
```

Fila real de la matriz regenerada en la copia:

```text
| RF-14 | Should | Cargar soporte PDF y crear gasto Propuesto | registro_gastos.feature:8 | `tests/integration/test_c5_invariantes.py::test_rf14_anulacion_con_motivo_libera_saldo` (req)<br>`tests/integration/test_c5_invariantes.py::test_rf14_segunda_anulacion_devuelve_409` (req)<br>`tests/integration/test_c5_invariantes.py::test_rf14_no_se_anula_un_gasto_propuesto` (req)<br>`tests/unit/test_rf14_anulacion.py::test_rf14_anulacion_con_motivo_libera_saldo` (req)<br>`tests/unit/test_rf14_anulacion.py::test_rf14_anulacion_exige_motivo_no_vacio` (req)<br>`tests/unit/test_rf14_anulacion.py::test_rf14_gasto_confirmado_no_se_edita` (req)<br>`tests/unit/test_rf14_anulacion.py::test_rf14_gasto_anulado_es_terminal` (req) | por requisito |
```

La fila cambió de `RF-03 / Must / directa` a `RF-14 / Should / por requisito`,
y E4 señala que la prueba enlazada ya no pertenece al requisito del escenario.
Ese es exactamente el comportamiento esperado: la matriz no se edita a mano.

## 6. Riesgos abiertos

- La cobertura es estática: no ejecuta pytest. Una prueba puede estar enlazada
  y fallar; eso lo detecta `pytest`, no esta Skill.
- El enlace `Escenario:` es manual. Si alguien edita el título del `.feature`,
  el enlace se rompe y el escenario aparece como no cubierto (E1) o la prueba
  como referencia inválida (E4); ese fallo es deliberado para forzar la
  sincronización, pero exige mantener los títulos estables.
- Los NFR de latencia, disponibilidad, recuperación y calidad no tienen prueba
  pytest: se miden con scripts y evidencia de E2-05. E3 los reporta y no se
  declaran cubiertos.
- La Skill no interpreta tablas de ejemplo ni `Esquema del escenario`; si el
  prototipo migra a `pytest-bdd` (T022), el enlace podrá sustituirse por el
  escenario real ejecutado por el arnés.
