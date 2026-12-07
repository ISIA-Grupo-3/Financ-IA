# 5. Construcción

## 5.1 Cómo se garantiza que el código es generado por IA y revisado

La constitución (E2-01) exige que el 100 % del código y de las configuraciones del Entregable 2 se genere con IA y lo revise una persona, con evidencia versionada. El equipo cumple esa regla con tres mecanismos, y cada uno tiene un límite que conviene conocer.

- **Trailer `AI-Session` en los commits.** La rama tiene 14 commits del Entregable 2 desde `6b3a0f7` hasta `841753d`. Trece llevan el trailer; el que no lo lleva es `3f461f5`, el cambio de modelo que se analiza en `06-limitaciones.md` (L-01). Los trailers de sesiones anteriores registran `DeepSeek V4.1 Flash 1017`.
- **Bitácora `docs/specs/prompt-logbook-2.md`.** Cada sesión registra técnica, prompt resumido, fallos, refinamiento, verificación y artefacto. Las sesiones PL-01 a PL-07 no declaran el modelo; PL-08 a PL-12 declaran DeepSeek V4.1 Flash 1017; la sesión C13 (PL-13) declara Claude Haiku 5.5.
- **Evidencia en `evidence/e2/`.** Hay 28 archivos: salidas de pruebas, mediciones de carga, registros de llamadas al LLM, matrices de cobertura y el PDF de C9. Cada medición indica fecha, comando y salida.

La revisión humana queda documentada en `skills/arch-guard/REVISION.md` y `skills/bdd-pytest-sync/REVISION.md`, con defectos reales de la primera versión y su corrección. Esos informes dicen «integrante del equipo» y no nombran a la persona que revisó. E2-01 pide quién revisó; ese dato falta en el repositorio.

## 5.2 Las dos Skills nuevas

El Entregable 2 añade dos verificadores deterministas. Ninguno usa IA ni ejecuta la aplicación, y ambos son externos al modelo que generó el código. La salida que se muestra es la de esta sesión, con la ruta de la raíz del repositorio sustituida por `<raíz>`.

### 5.2.1 `arch-guard` (C10)

Verifica las reglas B1 a B6 de fronteras, routers, SDK del LLM, MCP, contrato y aislamiento por organización (`skills/arch-guard/SKILL.md`). Comando: `.venv\Scripts\python.exe skills/arch-guard/scripts/arch_guard.py`.

```text
arch-guard — <raíz>

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 0
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 0
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 0
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 0

OK: 0 violaciones de arquitectura.
EXIT=0
```

Código de salida 0 sin violaciones, 1 con violaciones y 2 si falta un contrato. La primera versión no se aceptó tal cual; sus defectos y las mutaciones M1 a M4 están en el apartado 5.3.

### 5.2.2 `bdd-pytest-sync` (C11)

Compara los 42 escenarios de `docs/specs/features/*.feature` con las 113 pruebas de `tests/`. Exige que cada escenario Must tenga una prueba directa. La cobertura es declarativa: la prueba declara `@pytest.mark.rf` o `nfr` y una línea `Escenario:` en su docstring. La Skill no ejecuta pytest (`skills/bdd-pytest-sync/SKILL.md`). Comando: `.venv\Scripts\python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict`.

```text
bdd-pytest-sync — <raíz>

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
EXIT=0
```

Los siete NFR sin prueba pytest se miden con scripts, no con pruebas unitarias, o no se han medido (apartado 6.9). La Skill los reporta y no los declara cubiertos. La matriz versionada está en `evidence/e2/cobertura-bdd.md`.

## 5.3 Errores de la IA corregidos por el equipo

La tabla recoge los defectos que la IA introdujo y que el equipo detectó y corrigió. Cada fila indica cómo se detectó, qué regla o prueba lo fija y el commit donde aparece la corrección. Cuando un defecto se corrigió dentro del mismo commit que lo creó, se indica.

| # | Qué generó la IA | Cómo se detectó | Regla o prueba que lo fija | Commit de la corrección |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `arch-guard` v1 reportaba 29 endpoints sin implementar; la ruta omitía `src/` | Primera ejecución real sobre el repositorio | B5 frente a los routers existentes (REVISION §2, defecto 1) | `eb66084` (la Skill entra corregida) |
| 2 | `arch-guard` v1 comparaba rutas sin método HTTP | Revisión del AST contra el contrato | M2 de B5: `GET /api/v1/donantes/mutacion-m2` | `eb66084` |
| 3 | `arch-guard` v1 no inspeccionaba `select().where()`; B6 no verificaba ninguna consulta | Revisión del AST antes de aceptar el cero | M3-bis: se quita el filtro de organización en `DonanteSqlAlchemyRepository.listar` | `eb66084` |
| 4 | `arch-guard` v1 no reconocía `from google import genai` | Revisión de los imports reales de los adaptadores | Regla B3 con prefijo completo del SDK | `eb66084` |
| 5 | Código heredado: 8 routers importaban `infrastructure`; `asesoria_normativa` importaba `google-genai` | `arch-guard` sobre el repositorio | B2 y B3 | `eb66084` (routers movidos a `api/composition.py`) |
| 6 | `bdd-pytest-sync` v1 asignaba a cada prueba todos los escenarios de su requisito | Revisión semántica de E2-04 | M1: borrar la prueba de un escenario Must debe fallar | `9b142c4` |
| 7 | `bdd-pytest-sync` v1 ignoraba `pytestmark` de módulo y comparaba títulos sensibles a tildes | Primera ejecución real: huérfanos falsos y cobertura no detectada | E2 y E4 de la Skill | `9b142c4` |
| 8 | Planificación con `text-embedding-004`, que devuelve 404 en la cuenta (`research.md:58` y `:297`, `tasks.md:242`) | Llamada real a la API de embeddings (PL-07) | Ingesta real con `gemini-embedding-001` a 768 dimensiones | `cabfa11` en el código; los documentos de planificación no se actualizaron (L-03) |
| 9 | `POST /soportes` y `POST /gastos/{gastoId}/propuesta` aparecieron en el código sin contrato | Comparación con `openapi.yaml` (E2-02) | B5 y el orden contrato, código | `b8f3c17` (contrato actualizado antes del código) |
| 10 | Servidor MCP con logs a stdout, que corrompían el canal stdio; puerto 9000 | Prueba real de transporte stdio (PL-08) | `scripts/mcp/verificar_stdio.py` | `a57ffd6` |
| 11 | Dominio: `registrar_ejecucion(rubro, valor)` no podía validar INV-CON-03; `create_all` no creaba esquemas; `Gasto.anular` mutaba otro agregado | Pruebas unitarias e integración (PL-04) | 43 pruebas de C4 | `ba5dbc4` (corregido antes del commit) |
| 12 | El NIT de ejemplo del contrato MCP (900.123.456-6) exige pesos de izquierda a derecha; el algoritmo no estaba fijado | Cálculo del DV contra el ejemplo (PL-04) | Prueba del DV en el objeto `NIT` | `ba5dbc4` (corregido antes del commit) |
| 13 | PDF sin ESAL, donante ni totales por rubro; la ruta `POST /convenios/{id}/informes` no existía | Revisión del PDF contra la misión (PL-09) | Total igual a la suma de líneas; PDF de una página | `6210761` |
| 14 | Seed de carga que insertaba convenios antes que donantes (FK); impresión de una ruta relativa que fallaba | Ejecución de `seed_carga` y `load_test` (PL-12) | Carga de 10 min con 12.000 peticiones tras `--reset` | `9492072` (archivo nuevo, corregido antes del commit) |
| 15 | AD-02 nombraba `LLM_PROVIDER`; el código usa `LLM_MODE` | Revisión de nombres de variables (PL-06) | Validación de `LLM_MODE` en `Settings` | `b8f3c17` adoptó `LLM_MODE`; `DECISIONES.md` conserva `LLM_PROVIDER` (L-01) |

## 5.4 Qué se construyó en la sesión C13

La sesión C13 consolidó el Entregable 2 en `grupo-3-e2.docx`. No cambió código de la aplicación. Trabajó en este orden:

1. **Auditoría previa (paso 0).** Historial de git, `pytest`, `arch-guard`, `bdd-pytest-sync --strict` y `rtm-audit`. Todas pasaron. Se revisó además la coherencia entre los documentos y el código, y de ahí salieron los hallazgos de `06-limitaciones.md`.
2. **Consultas al responsable.** Se preguntaron cuatro puntos que el repositorio no resolvía: correos y usuarios de GitHub, membrete del E1, modelo vigente y la fuente del diagrama LangGraph del E1. El responsable decidió no incluir correos, dejar el membrete con lo verificado, mantener `gemini-3.5-flash-lite` y citar el diagrama del E1 como fuente externa.
3. **Redacción.** Las secciones `00` a `07` se escribieron contrastando cada afirmación con su archivo o su salida. Las figuras se generaron desde `.mmd` con mermaid.ink y se revisaron visualmente. Una de las secuencias se corrigió después de comprobar el código: la extracción no es asíncrona.
4. **Construcción.** `scripts/build_reporte.py` concatena las secciones, valida marcadores, rutas y figuras, convierte con pypandoc-binary usando `reference.docx` y ajusta las tablas. El modo `--verificar` comprueba el resultado.
5. **Verificación.** Las compuertas del build y del modo `--verificar` se detallan en `evidence/e2/c13-reporte.md`.

Esta sección, las figuras y el script son los artefactos de C13. No se generó ningún PDF.
