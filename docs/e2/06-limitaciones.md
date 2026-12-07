# 6. Limitaciones

Cada limitación lleva la ruta del archivo o la línea que la demuestra. Un límite que solo consta en opinión no aparece en esta sección. Se indica si está abierto o si la sesión lo acotó.

## 6.1 L-01. Deriva de decisiones: modelo y nombres de variables

- **Evidencia.** La decisión cerrada de la misión fijaba `gemini-2.5-flash` por defecto. El código lo define como `gemini-3.5-flash-lite` (`src/financia/shared/infrastructure/config.py:33`), lo mismo que `.env.example:15`. `docs/e2/DECISIONES.md` tiene «Gemini 2.5 Flash» en el título de AD-02 (línea 69), pero en el cuerpo (línea 93) fija `gemini-3.5-flash-lite` por defecto. El commit `3f461f5` cambió esos documentos y las pruebas, sin trailer `AI-Session` y sin entrada en la bitácora.
- **Nombres.** AD-02 nombra `LLM_MODEL` y `LLM_PROVIDER` (líneas 92 y 95). El código lee `GEMINI_MODEL` y `LLM_MODE`. `specs/007-prototipo-financia/quickstart.md` (líneas 18 y 25) conserva `LLM_PROVIDER`.
- **Efecto.** Por decisión del responsable de la sesión C13, el modelo vigente es `gemini-3.5-flash-lite`, que es el que usó la medición C12 (`evidence/e2/nfr-mediciones.md`, tabla de entorno). La decisión está tomada, pero `DECISIONES.md` y el quickstart no la reflejan todavía.
- **Estado.** Abierto en la documentación; resuelto en la decisión.

## 6.2 L-02. Eventos sin despachador y aislamiento sin RLS

- **Eventos.** `src/financia/shared/infrastructure/outbox.py` solo inserta filas (`OutboxRepository.anexar`). El campo `published_at` aparece únicamente en `models.py:95`. Ningún código publica eventos, marca `published_at` ni escribe en `shared.eventos_consumidos`. AD-03 y `contracts/eventos.md` describen un despachador que no existe. La entrega «al menos una vez» no está implementada. La bitácora sí se escribe en la misma transacción que el cambio, como exige RF-13.
- **Aislamiento.** `data-model.md` §1 dice que «RLS se activa en las tablas de negocio». Una búsqueda de `ROW LEVEL` y `CREATE POLICY` en `src/` e `infra/` no devuelve nada. El aislamiento depende de los filtros de aplicación, que verifica B6 con análisis estático y unas pocas pruebas de aislamiento. La medición C12 lo reconoce: «no se ejecutó la suite de 100 pruebas de aislamiento» (`nfr-mediciones.md`, NFR-10).
- **Estado.** Abierto.

## 6.3 L-03. Contratos y planes que contradicen el código

| Documento | Afirma | Realidad verificada |
| :--- | :--- | :--- |
| `specs/007-prototipo-financia/research.md:58` y `:297`; `tasks.md:242` | Embeddings con `text-embedding-004` | El código usa `gemini-embedding-001` (`asesoria_normativa/infrastructure/embeddings.py`, creado en `cabfa11`). El modelo anterior devuelve 404 en la cuenta (PL-07). |
| `specs/007-prototipo-financia/plan.md:111` | E2-05 «PASS» con `scripts/load/`, `extraction/`, `monitor/`, `backup/` y `security/` | Ninguna de esas carpetas existe. Las mediciones están en `scripts/load_test.py`, `scripts/resilience/`, `scripts/concurrency/` y `scripts/assistant_latency.py`. |
| `plan.md:577-587` | Mediciones con k6 en `scripts/load/*.js` | No hay scripts k6. `docs/specs/sdd/requirements.yaml:122` pide «(k6)» para NFR-01; la medición usa `scripts/load_test.py` con httpx. |
| `docs/e2/DECISIONES.md:382-387` | Rutas `scripts/load/`, `scripts/extraction/` y `nfr11_confirmaciones.js` | Las rutas no existen; el script de NFR-11 es `.py`. |
| `specs/007-prototipo-financia/quickstart.md:25-29` | JWT, `infra/docker-compose.yml` y `scripts/seed/seed_demo.py` | Ninguno existe. La autenticación es por cabeceras, el compose está en la raíz y el seed es `scripts/seed.py`. |
| `evidence/e2/pl-02-plan.md:129` | Se agregó `scripts/security/nfr10_aislamiento.py` | El archivo no existe en el repositorio. |
| `docs/e2/DECISIONES.md`, AD-05 | «La extracción es asíncrona: … los reintentos ocurren fuera del request» | La extracción ocurre dentro del request (`api/routers/gastos.py:361-371` y `:454`). Ver 6.6. |

E2-02 pide contrato antes que código. En el historial, el contrato de `POST /soportes` y `POST /gastos/{gastoId}/propuesta` entra en el mismo commit que el código (`b8f3c17`), así que git no puede demostrar el orden. La bitácora afirma que el contrato se actualizó primero (PL-06), pero esa afirmación no es comprobable desde el historial.

- **Estado.** Abierto. Los documentos de planificación no se sincronizaron con las correcciones de código.

## 6.4 L-04. Pruebas que pasan sin probar lo declarado

1. **Los escenarios Gherkin no se ejecutan.** Una búsqueda de `pytest_bdd`, `scenarios(` y `docs/specs/features` en `tests/` no devuelve nada. La cobertura «24/24 Must» es la línea `Escenario:` que la prueba declara en su docstring y que `bdd-pytest-sync` comprueba como texto. Es trazabilidad documental, no ejecución de comportamiento.
2. **La primera versión habría pasado la mutación de borrado.** Con la versión inicial de `bdd-pytest-sync`, borrar la única prueba de un escenario Must no habría fallado (REVISION §2, defecto 1). Se corrigió en `9b142c4`.
3. **La prueba real de Gemini se omite por defecto.** `tests/integration/test_c6_llm_real.py` se salta si no hay `RUN_LLM_TESTS=1` y `GEMINI_API_KEY`. El resultado «113 passed, 1 skipped» no incluye ninguna llamada real.
4. **Siete NFR no tienen prueba pytest.** Son NFR-01, 02, 03, 04, 07, 08 y 09 (`bdd-pytest-sync`, E3). Con `--strict` no bloquean, porque los NFR no declaran prioridad Must.
5. **NFR-09 se midió con otra cosa.** En C12, las 20 consultas degradaron a búsqueda léxica (20/20). El resultado 6/20 Fundamentadas no es evidencia de calidad (`nfr-mediciones.md`, §4.5). En PL-07 la ingesta indexó 8 fragmentos con `degradado=False`; la causa del cambio entre PL-07 y C12 no está registrada.
6. **Un veredicto no cuadra con su número.** `nfr-mediciones.md` marca NFR-06 como «Cumple», pero el aviso medido es de 1,115 ms y NFR-06 exige ≤ 1.000 ms. Este documento corrige el veredicto. El archivo de evidencia no se modificó en esta sesión.

- **Estado.** Acotado en parte: la trazabilidad se verifica, pero la ejecución BDD y la prueba real de LLM no están cubiertas por la suite.

## 6.5 L-05. Operación y entorno de reproducción

- **Seed solo desde el host.** `scripts/seed.py:110` reemplaza `@db:` por `@localhost:`. `docker compose exec api python scripts/seed.py` falla con `Connect call failed ('127.0.0.1', 5432)`, según se comprobó en esta sesión. Por eso la instrucción de arranque usa el `.venv` del host.
- **Node.js no está instalado.** `npm test` (Vitest) y `npm run build` no se ejecutaron en C13. Tampoco `npx @mermaid-js/mermaid-cli`: las figuras se renderizaron con mermaid.ink, y el fallback está autorizado en la misión.
- **Versiones.** El `.venv` usa Python 3.13.7; la imagen Docker usa Python 3.12 (`Dockerfile.api`), y `pyproject.toml` exige 3.12 o superior.
- **Instalación.** El `.venv` no incluía pip. Las dependencias de C13 (`pypandoc-binary` y `python-docx`) se instalaron con `uv pip`.

## 6.6 L-06. Diferencias entre el E1 y lo construido

- **LangGraph frente a máquina de estados.** AD-07 dice que el E1 dibujó un agente LangGraph. El diagrama vive en el PDF del E1, fuera del repositorio; no se pudo verificar aquí. Dentro del repositorio, LangGraph aparece solo en documentos y comentarios del E2 (`git grep -i langgraph`). La máquina de estados de `flujo.py` cumple la misma función con cinco pasos finitos y sin runtime adicional.
- **Autenticación.** El E1 (`specs/006-identidad-auditoria-mcp/spec.md`) habla de autenticación por token del usuario. El prototipo acepta las cabeceras `X-Organizacion-Id`, `X-User-Id`, `X-Actor-Tipo` y `X-Scopes`. El comentario de `src/financia/api/deps.py` indica que JWT sustituirá esa lógica. Quien envía las cabeceras correctas actúa como ese usuario, por lo que NFR-10 solo se cumple en el prototipo.
- **Extracción síncrona.** AD-05 promete una API que responde en ≤ 1.000 ms mientras la extracción se reintenta fuera del request. El código ejecuta la cadena dentro de `POST /gastos/{gastoId}/propuesta`. Con las constantes del código (cuatro intentos con timeout de 12 s y esperas de 1, 2 y 4 s), el peor caso es de unos 55 s antes de responder. Ese caso no se midió.

## 6.7 L-07. Exactitud de la extracción frente a NFR-08

- NFR-08 exige ≥ 90 % de campos y ≥ 95 % en NIT y valor sobre 50 soportes etiquetados. Ese conjunto no existe en el repositorio y no se ejecutó (`nfr-mediciones.md`, NFR-08).
- En PL-09, la extracción real devolvió los cinco campos con confianza 1,0 (`evidence/e2/pl-09-c9-salida-donante.md`, línea 147). Una confianza uniforme de 1,0 es lo que declara el modelo, no una comparación contra valores verdaderos. Sirve como señal de que la Confianza no está calibrada.
- La prueba real de extracción de C6 se omitió por cuota (`nfr-mediciones.md`, NFR-03). No hay ninguna medición de exactitud.

## 6.8 L-08. Corpus normativo y umbral en degradación

- El corpus tiene 3 documentos y 8 fragmentos (PL-07). El corpus oficial no está en el repositorio; el equipo curó textos públicos (`corpus/README.md`). Una respuesta sobre un tema que no esté en esos fragmentos devuelve SinFundamento, aunque la norma exista.
- Cuando la búsqueda vectorial no devuelve nada, `ResponderConsulta` usa una puntuación léxica y aplica el mismo umbral 0,75 (`src/financia/contexts/asesoria_normativa/application/responder_consulta.py:92-97` y `:173`; `lexico.py:146`). Un puntaje léxico no mide relevancia semántica, así que en ese modo el umbral no significa lo mismo. C12 operó así en 20 de 20 consultas.

## 6.9 Estado de cada NFR a 2026-12-07

Los RF-01 a RF-15 tienen al menos una prueba declarada; el análisis de `bdd-pytest-sync` no reporta RF sin prueba. Para los NFR, el estado es el siguiente.

| NFR | Requisito | Estado | Evidencia |
| :--- | :--- | :--- | :--- |
| NFR-01 | P95 ≤ 300 ms, P99 ≤ 800 ms, 20 RPS durante 10 min | **Cumple.** Método distinto del pedido (k6, L-03) | `evidence/e2/load-nfr01-10min.md` |
| NFR-02 | P95 ≤ 6.000 ms, P99 ≤ 10.000 ms; primer token P95 ≤ 2.000 ms | **Parcial.** P95 y P99 cumplen; el primer token no se mide | `evidence/e2/nfr02-asistente.md` |
| NFR-03 | P95 ≤ 12.000 ms, P99 ≤ 20.000 ms en extracción | **No medido** | Ninguna |
| NFR-04 | 20 RPS API y 2 RPS asistente, 10 min, 5xx ≤ 0,5 % | **Parcial.** La API cumple; la carga combinada no se ejecutó | `evidence/e2/load-nfr01-10min.md` |
| NFR-05 | Disponibilidad ≥ 99,5 % mensual | **No medido** (sin monitor de 30 días) | Ninguna |
| NFR-06 | Reintentos 1, 2 y 4 s; circuito; aviso ≤ 1.000 ms | **Parcial.** Reintentos y circuito cumplen; el aviso (1.115 ms) no | `evidence/e2/nfr06-resiliencia.json` |
| NFR-07 | RPO ≤ 24 h, RTO ≤ 4 h | **No medido** (sin simulacro de restauración) | Ninguna |
| NFR-08 | ≥ 90 % de campos; ≥ 95 % en NIT y valor | **No medido** (L-07) | Ninguna |
| NFR-09 | ≥ 85 % con cita; 100 % de Fundamentadas con cita; ≥ 90 % SinFundamento | **No medido** con 30 + 10 preguntas. PL-07: 9 de 9 y 4 de 4, muestra pequeña | `evidence/e2/pl-07-consultas.json`, `pl-07-fuera-corpus.json` |
| NFR-10 | 0 fugas en 100 pruebas; TLS ≥ 1,2; AES-256 en reposo | **No medido.** Sin suite de 100 pruebas, sin RLS (L-02); TLS y cifrado en reposo no se verificaron | `nfr-mediciones.md`, NFR-10 |
| NFR-11 | 0 sobre-ejecuciones con 50 confirmaciones simultáneas | **Cumple** | `evidence/e2/nfr11-concurrencia.md` |

## 6.10 L-09. Trazabilidad de la IA

- El commit `3f461f5` no lleva trailer `AI-Session`, aunque cambió el modelo y tocó decisiones (L-01).
- Las sesiones PL-01 a PL-07 no declaran modelo. Desde PL-08 la bitácora lo declara.
- Los informes REVISION de las dos Skills no nombran a la persona que revisó. E2-01 exige ese dato.
- Los 14 commits del E2 tienen un único autor de git (`DiegoPhd`). El historial no permite atribuir el trabajo a cada integrante (`01-equipo.md`, apartado 1.2).

Estas tres brechas no afectan a la corrección del software, pero impiden auditar con precisión quién revisó qué.
