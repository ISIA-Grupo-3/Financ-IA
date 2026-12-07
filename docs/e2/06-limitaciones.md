# 6. Limitaciones de la IA, Hallazgos y Lecciones Aprendidas

Cada limitación lleva la ruta o la línea que la demuestra. Se indica si está abierta o si la sesión la acotó. La tabla relaciona cada categoría pedida con el caso que la ilustra.

| Categoría | Caso concreto | Sección |
| :--- | :--- | :--- |
| Pérdida de contexto entre sesiones | Modelo y variables que cambiaron sin actualizar la decisión (L-01) | 6.1 |
| Ruptura de reglas de diseño | Routers que importaban `infrastructure`; RLS prevista y no implementada; eventos sin despachador (L-02) | 6.2 |
| Errores de integración | Contratos y planificación desactualizados; embeddings retirados; seed incompatible con el contenedor (L-03, L-05) | 6.3, 6.5 |
| Pruebas engañosas | Escenarios que no se ejecutan; prueba real omitida; veredicto NFR-06 que no cuadra con su número (L-04) | 6.4 |
| Diferencias entre lo diseñado y lo generado | LangGraph frente a máquina de estados; autenticación por cabeceras; extracción síncrona (L-06) | 6.6 |

## 6.1 L-01. Pérdida de contexto: modelo y variables

La decisión de la misión fijaba `gemini-2.5-flash` por defecto. El código define `gemini-3.5-flash-lite` (`src/financia/shared/infrastructure/config.py:33`), y `DECISIONES.md` lo tiene en el cuerpo de AD-02 (línea 93), pero su título sigue diciendo «Gemini 2.5 Flash» (línea 69). El commit `3f461f5` hizo el cambio sin trailer y sin entrada en la bitácora. AD-02 nombra `LLM_MODEL` y `LLM_PROVIDER`; el código lee `GEMINI_MODEL` y `LLM_MODE`. Por decisión del responsable, el modelo vigente es `gemini-3.5-flash-lite`, y es el que usó la medición C12. **Estado:** la decisión está tomada; la documentación no la refleja todavía.

## 6.2 L-02. Ruptura de reglas de diseño: eventos y aislamiento

- **Eventos.** `shared/infrastructure/outbox.py` solo inserta filas. `published_at` aparece únicamente en `models.py:95`. Ningún código publica eventos ni escribe `shared.eventos_consumidos`. AD-03 y `contracts/eventos.md` describen un despachador que no existe. La bitácora sí se escribe en la misma transacción (RF-13).
- **Aislamiento.** `data-model.md` §1 dice que «RLS se activa en las tablas de negocio», pero una búsqueda de `ROW LEVEL` y `CREATE POLICY` en `src/` e `infra/` no devuelve nada. El aislamiento depende de filtros de aplicación, verificados por B6 y por pruebas puntuales. La suite de 100 pruebas de NFR-10 no se ejecutó (`nfr-mediciones.md`).

**Estado:** abierto.

## 6.3 L-03. Contratos y planes que contradicen el código

| Documento | Afirma | Realidad verificada |
| :--- | :--- | :--- |
| `research.md:58` y `:297`; `tasks.md:242` | Embeddings con `text-embedding-004` | El código usa `gemini-embedding-001`; el modelo anterior devuelve 404 (PL-07). |
| `plan.md:111` | E2-05 «PASS» con `scripts/load/`, `extraction/`, `monitor/`, `backup/` y `security/` | Ninguna carpeta existe. |
| `plan.md:577-587` y `requirements.yaml:122` | Medición de NFR-01 con k6 | No hay scripts k6; la medición usa `scripts/load_test.py` (httpx). |
| `quickstart.md:25-29` | JWT, `infra/docker-compose.yml`, `scripts/seed/seed_demo.py` | Ninguno existe. La autenticación es por cabeceras. |
| `DECISIONES.md`, AD-05 | Extracción asíncrona, reintentos fuera del request | Ocurre dentro del request (`api/routers/gastos.py:361-371` y `:454`). |

E2-02 exige contrato antes que código. En el historial, el contrato de `POST /soportes` y de `POST /gastos/{gastoId}/propuesta` entra en el mismo commit que el código (`b8f3c17`), así que git no permite demostrar el orden.

**Estado:** abierto. Los documentos de planificación no se sincronizaron con las correcciones de código.

## 6.4 L-04. Pruebas que pasan sin probar lo declarado

1. **Los escenarios Gherkin no se ejecutan.** Ningún archivo de `tests/` importa `pytest_bdd` ni lee `docs/specs/features`. La cobertura «24/24 Must» es la línea `Escenario:` que la prueba declara y que `bdd-pytest-sync` comprueba como texto.
2. **La primera versión de `bdd-pytest-sync` habría pasado la mutación M1.** Borrar la única prueba de un escenario Must no habría fallado (REVISION §2). Se corrigió en `9b142c4`.
3. **La prueba real de Gemini se omite por defecto.** `test_c6_llm_real.py` se salta sin `RUN_LLM_TESTS=1`. El «113 passed, 1 skipped» no incluye ninguna llamada real.
4. **Siete NFR no tienen prueba pytest:** NFR-01, 02, 03, 04, 07, 08 y 09.
5. **NFR-09 se midió con búsqueda léxica.** En C12 las 20 consultas degradaron (20/20). El 6/20 Fundamentadas no es evidencia de calidad (`nfr-mediciones.md`, §4.5). No se registra la causa del cambio respecto a PL-07, donde la ingesta indexó 8 fragmentos con `degradado=False`.
6. **Un veredicto no cuadra con su número.** `nfr-mediciones.md` marca NFR-06 como «Cumple», con un aviso de 1.115 ms frente a los 1.000 ms exigidos. Este documento corrige el veredicto; el archivo de evidencia no se modificó.

**Estado:** acotado en parte. La trazabilidad se verifica; la ejecución BDD y la prueba real de LLM no están cubiertas.

## 6.5 L-05. Errores de integración y de operación

- **Seed solo desde el host.** `scripts/seed.py:110` reemplaza `@db:` por `@localhost:`. Dentro del contenedor falla con `Connect call failed ('127.0.0.1', 5432)`, según se comprobó.
- **Orden de carga.** El seed masivo insertaba convenios antes que donantes, y PostgreSQL rechazaba la FK. Se corrigió en `9492072` (PL-12).
- **Herramientas ausentes.** Node.js no está instalado: `npm test` y `npm run build` no se ejecutaron en C13. Las figuras se renderizaron con mermaid.ink.
- **Versiones.** El `.venv` usa Python 3.13.7; la imagen Docker usa 3.12.

## 6.6 L-06. Diferencias entre lo diseñado y lo generado

- **LangGraph frente a máquina de estados.** AD-07 dice que el E1 dibujó un agente LangGraph. Ese diagrama está en el PDF del E1, fuera del repositorio, y no se pudo verificar aquí. En el repositorio, LangGraph solo aparece en documentos y comentarios del E2.
- **Autenticación.** El E1 (`specs/006-identidad-auditoria-mcp/spec.md`) habla de token de usuario. El prototipo acepta cabeceras `X-Organizacion-Id`, `X-User-Id`, `X-Actor-Tipo` y `X-Scopes` (`api/deps.py`, cuyo comentario anuncia JWT). Quien envía las cabeceras correctas actúa como ese usuario. NFR-10 solo se cumple para el prototipo.
- **Extracción síncrona.** AD-05 promete una respuesta ≤ 1.000 ms con reintentos fuera del request. El código ejecuta la cadena dentro de `POST /gastos/{gastoId}/propuesta`. Con las constantes del código (cuatro intentos de 12 s y esperas de 1, 2 y 4 s), el peor caso son unos 55 s. No se midió.

## 6.7 L-07. Exactitud de la extracción frente a NFR-08

NFR-08 exige ≥ 90 % de campos y ≥ 95 % en NIT y valor sobre 50 soportes etiquetados. Ese conjunto no existe en el repositorio. En PL-09, la extracción real devolvió los cinco campos con confianza 1,0 (`evidence/e2/pl-09-c9-salida-donante.md`, línea 147). Esa confianza es lo que declara el modelo, no una comparación contra valores verdaderos. No hay ninguna medición de exactitud.

## 6.8 L-08. Corpus normativo y umbral en degradación

El corpus tiene 3 documentos y 8 fragmentos (PL-07); el corpus oficial no está en el repositorio. Cuando la búsqueda vectorial no devuelve nada, `ResponderConsulta` usa una puntuación léxica y aplica el mismo umbral 0,75 (`asesoria_normativa/application/responder_consulta.py:92-97` y `:173`; `lexico.py:146`). Un puntaje léxico no mide relevancia semántica, así que en ese modo el umbral no significa lo mismo. C12 operó así en 20 de 20 consultas.

## 6.9 Estado de cada NFR a 2026-12-07

Los RF-01 a RF-15 tienen al menos una prueba declarada; `bdd-pytest-sync` no reporta RF sin prueba.

| NFR | Estado | Evidencia |
| :--- | :--- | :--- |
| NFR-01 | **Cumple** (con método distinto del pedido: httpx en lugar de k6) | `load-nfr01-10min.md` |
| NFR-02 | **Parcial**: P95 y P99 cumplen; el primer token no se mide | `nfr02-asistente.md` |
| NFR-03 | **No medido** | Ninguna |
| NFR-04 | **Parcial**: la API cumple; la carga combinada no se ejecutó | `load-nfr01-10min.md` |
| NFR-05 | **No medido** (sin monitor de 30 días) | Ninguna |
| NFR-06 | **Parcial**: reintentos y circuito cumplen; el aviso (1.115 ms) no | `nfr06-resiliencia.json` |
| NFR-07 | **No medido** (sin simulacro de restauración) | Ninguna |
| NFR-08 | **No medido** (L-07) | Ninguna |
| NFR-09 | **No medido** con 30 + 10 preguntas; PL-07: 9 de 9 y 4 de 4, muestra pequeña | `pl-07-consultas.json` |
| NFR-10 | **No medido**: sin suite de 100 pruebas, sin RLS (L-02); TLS y cifrado no verificados | `nfr-mediciones.md` |
| NFR-11 | **Cumple** | `nfr11-concurrencia.md` |

## 6.10 Partes más difíciles de construir

- **Concurrencia en la confirmación (NFR-11, AD-06).** La especificación pide exactamente 10 aceptadas y 40 rechazadas, pero AD-06 limita los reintentos a tres; con tres reintentos el resultado dependía del planificador. La solución fue un lock por organización en el middleware, la columna `version` y un reintento que relee el convenio y revalida la invariante (PL-05). El precio es un P95 de 644 ms bajo contención extrema.
- **Trazabilidad escenario-prueba (E2-04).** La primera versión de `bdd-pytest-sync` contaba como prueba de un escenario cualquier prueba de su requisito. La solución fue exigir la línea `Escenario:` y una mutación que confirme que el gate falla (PL-11).
- **Frontera entre contextos (E2-03).** Ocho routers importaban repositorios concretos. Se movieron a `api/composition.py` (PL-10). La regla no detecta imports dinámicos.
- **Integración con el proveedor de IA.** El modelo de embeddings de la planificación devolvía 404 (PL-07). La resiliencia se midió con esperas reales de 1,009, 2,015 y 4,007 s (PL-12).
- **Exactitud de la extracción.** Es la parte que menos se pudo verificar (6.7).

## 6.11 Lecciones aprendidas

1. **Un verificador externo sirve solo si se prueba con mutaciones.** En dos Skills, la primera versión pasaba sin verificar nada; solo las mutaciones lo pusieron en evidencia.
2. **Las decisiones deben quedar en archivos que se comparen con el código.** Las discrepancias de modelo y de variables aparecieron al contrastar `config.py` con `DECISIONES.md`, no por memoria de la IA.
3. **El contrato debe preceder al código, y en el historial debe poder verse.** En git, contrato y código entran en el mismo commit.
4. **Un cero no es una medición.** Cobertura del 100 %, cero violaciones o un «Cumple» solo valen si el número se contrasta con el umbral y con la regla que lo produce (6.4, veredicto de NFR-06).
