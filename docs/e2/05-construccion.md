# 5. Construcción con IA y Revisión Humana

## 5.1 Evidencia de generación con IA y revisión humana

La constitución (E2-01) exige que el 100 % del código y de las configuraciones del Entregable 2 se genere con IA y lo revise una persona, con evidencia versionada. El repositorio **no permite demostrar ese 100 %**. Demuestra lo siguiente, con sus límites:

- **Trailer `AI-Session`.** Trece de los catorce commits del Entregable 2 lo llevan. El que no lo lleva, `3f461f5`, cambió el modelo por defecto (`06-limitaciones.md`, L-01).
- **Bitácora `docs/specs/prompt-logbook-2.md`.** Cada sesión registra técnica, prompt, fallos, refinamiento, verificación y artefacto. PL-01 a PL-07 no declaran modelo; PL-08 a PL-12 declaran DeepSeek V4.1 Flash 1017, y PL-13 declara Claude Haiku 5.5.
- **Evidencia en `evidence/e2/`.** Hay 28 archivos con pruebas, mediciones, registros de llamadas al LLM y matrices de cobertura.
- **Revisión humana.** Los `REVISION.md` de las dos Skills documentan defectos reales de la primera versión y su corrección. Dicen «integrante del equipo» y no nombran a la persona que revisó, aunque E2-01 lo exige.
- **Límite de autoría.** Los catorce commits del Entregable 2 tienen un único autor de git (`DiegoPhd`). La atribución por integrante no se puede verificar en el historial.

## 5.2 Skills de arquitectura y programación

El Entregable 2 añade dos verificadores deterministas. Ninguno usa IA ni ejecuta la aplicación, y ambos son externos al modelo que generó el código. Las dos Skills nuevas son:

| Skill | Qué verifica | Cómo se ejecuta | Resultado en esta entrega |
| :--- | :--- | :--- | :--- |
| `arch-guard` (C10) | Reglas B1 a B6: fronteras entre contextos, routers sin `infrastructure`, SDK del LLM confinado, MCP sin SQLAlchemy, OpenAPI y MCP sincronizados con el código, y `organizacion_id` en las lecturas | `.venv\Scripts\python.exe skills/arch-guard/scripts/arch_guard.py` | 0 violaciones; código de salida 0 |
| `bdd-pytest-sync` (C11) | Que cada escenario Must de `docs/specs/features` tenga una prueba que lo declare con la línea `Escenario:`; detecta pruebas huérfanas y requisitos sin prueba. No ejecuta pytest | `.venv\Scripts\python.exe skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict` | 24 de 24 Must con prueba directa; 113 pruebas trazadas y 0 huérfanas; siete NFR sin prueba pytest; código de salida 0 |

El diseño de ambas Skills es el mismo: una regla se considera válida solo si una mutación deliberada la hace fallar. Así se demostró que `arch-guard` detecta un import cruzado, un endpoint sin contrato, una tabla sin `organizacion_id` y un import de SQLAlchemy en el MCP (mutaciones M1 a M4 y M3-bis). En `bdd-pytest-sync`, las mutaciones M1 a M3 comprobaron que borrar la prueba de un escenario Must hace fallar el gate. Las Skills de C13 no cambiaron. `rtm-audit` (A1 a A9) y `ddd-bdd-impact` completan el conjunto de verificadores del proyecto.

## 5.3 Errores de la IA corregidos por el equipo

Cada fila indica qué generó la IA, cómo se detectó, qué regla o prueba lo fija y el commit donde se corrigió. Cuando el defecto se corrigió antes del commit que lo introdujo, se indica.

| # | Qué generó la IA | Cómo se detectó | Regla o prueba | Commit |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `arch-guard` v1 reportaba 29 endpoints sin implementar (ruta sin `src/`) | Primera ejecución real | B5 (REVISION §2, defecto 1) | `eb66084` |
| 2 | `arch-guard` v1 comparaba rutas sin método HTTP | Revisión del AST | M2 de B5 | `eb66084` |
| 3 | `arch-guard` v1 no inspeccionaba `select().where()`: B6 no verificaba ninguna consulta | Revisión del AST antes de aceptar el cero | M3-bis | `eb66084` |
| 4 | `arch-guard` v1 no reconocía `from google import genai` | Revisión de imports reales | B3 con prefijo completo | `eb66084` |
| 5 | Código heredado: 8 routers importaban `infrastructure`; `asesoria_normativa` importaba `google-genai` | `arch-guard` sobre el repositorio | B2 y B3 | `eb66084` |
| 6 | `bdd-pytest-sync` v1 asignaba a cada prueba todos los escenarios de su requisito | Revisión de E2-04 | M1: borrar la prueba de un Must debe fallar | `9b142c4` |
| 7 | `bdd-pytest-sync` v1 ignoraba `pytestmark` y comparaba títulos sensibles a tildes | Primera ejecución real | E2 y E4 | `9b142c4` |
| 8 | Planificación con `text-embedding-004`, que devuelve 404 en la cuenta | Llamada real a la API de embeddings | Ingesta real con `gemini-embedding-001` | `cabfa11` en código; la planificación no se actualizó (L-03) |
| 9 | `POST /soportes` y `POST /gastos/{id}/propuesta` aparecieron sin contrato | Comparación con `openapi.yaml` (E2-02) | B5 | `b8f3c17` |
| 10 | Servidor MCP con logs a stdout, que corrompían stdio; puerto 9000 | Prueba real de stdio | `verificar_stdio.py` | `a57ffd6` |
| 11 | `registrar_ejecucion` sin fecha de soporte; `create_all` sin esquemas; `Gasto.anular` mutaba otro agregado | Pruebas unitarias e integración | 43 pruebas de C4 | `ba5dbc4` (antes del commit) |
| 12 | DV del NIT de ejemplo (900.123.456-6) sin algoritmo fijado | Cálculo del DV contra el ejemplo | Prueba del DV en `NIT` | `ba5dbc4` (antes del commit) |
| 13 | PDF sin ESAL, donante ni totales; ruta `POST /convenios/{id}/informes` inexistente | Revisión del PDF frente a la misión | Total igual a la suma de líneas | `6210761` |
| 14 | Seed de carga que insertaba convenios antes que donantes; impresión de ruta relativa | Ejecución de `seed_carga` y `load_test` | Carga de 10 min tras `--reset` | `9492072` (antes del commit) |
| 15 | AD-02 nombraba `LLM_PROVIDER`; el código usa `LLM_MODE` | Revisión de variables | Validación de `LLM_MODE` en `Settings` | `b8f3c17` (`DECISIONES.md` no se corrigió; L-01) |

## 5.4 Flujo de la sesión C13

1. **Auditoría previa.** Historial de git, `pytest`, `arch-guard`, `bdd-pytest-sync --strict` y `rtm-audit`. Todas pasaron. Después se contrastaron las afirmaciones de los documentos con el código, y ahí salieron los hallazgos de la sección 6.
2. **Decisiones del responsable.** Se resolvieron cuatro contradicciones: no incluir correos, mantener `gemini-3.5-flash-lite`, citar el LangGraph del E1 como fuente externa y dejar los usuarios de GitHub en blanco.
3. **Redacción y figuras.** Las figuras se generaron desde `.mmd` con mermaid.ink y se revisaron visualmente. La figura 5 se reescribió después de leer el código.
4. **Construcción y verificación.** `scripts/build_reporte.py` genera el documento con pypandoc-binary y `reference.docx`; `--verificar` comprueba secciones, figuras, tablas y marcadores. La evidencia está en `evidence/e2/c13-reporte.md`.
