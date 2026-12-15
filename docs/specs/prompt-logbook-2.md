# Prompt Logbook — Entregable 2

Bitácora de sesiones de desarrollo asistido con IA para el Entregable 2 de
FinancIA (ISIA 2026-II, Grupo 3). Registra la técnica, el prompt resumido, lo
que falló o quedó ambiguo, el refinamiento, la verificación y el artefacto de
cada sesión.

**Regla del proyecto (constitución 1.1.0):** el 100 % del código y de las
configuraciones se genera con IA y se revisa humanamente; toda salida se valida
con un verificador determinista externo y el resultado real se guarda en
`evidence/e2/`.

---

## 1. Resumen de iteraciones

| # | Objetivo | Qué falló o quedó ambiguo | Refinamiento | Resultado |
| :--- | :--- | :--- | :--- | :--- |
| PL-01 | Gobernanza E2 y especificación del prototipo 007 | Faltaban `specs/007-prototipo-financia/*` y `docs/e2/DECISIONES.md`; el borde RAG en 0,75 era ambiguo entre "por debajo" y "supera" | Se derivó el spec solo del SDD y se aplicó la fuente de verdad: INV-NOR-01 exige superar 0,75 | Constitución 1.1.0 y `specs/007-prototipo-financia/spec.md` con 15/15 RF y 11/11 NFR |
| PL-02 | Diseño técnico 007 con spec-kit, contratos y AD-01..AD-06 | US7.2 asumía una herramienta MCP de confirmación que no está entre las 5; NFR-06 no definía el aviso con extracción asíncrona; RF-11 no definía el corte; faltaban contratos, plan, tareas y ADs; NFR-06/NFR-10 no tenían script en `scripts/` | Se resolvió `registrar_gasto(confirmar=true)` con scope humano `gastos:write` sin sexta herramienta; R-18/R-19; `SaldoInforme`; scripts de resiliencia/aislamiento; `x-permisos` por operación | 10 artefactos; 15/15 RF, 11/11 NFR, 146 tareas, OpenAPI 3.1 válido, 28/28 campos citados |
| PL-03 | Esqueleto ejecutable C3: estructura, settings, logging JSON, Problem Details, `/health`, `/ready` y Compose | La misión pedía `/health` y `/ready`, pero el contrato, `plan.md` y `tasks.md` T020 definían `/api/v1/salud` y `/api/v1/listo`; no existía `.env`; la sonda de pgvector no estaba especificada | Se preguntó y se acordó implementar `/health` y `/ready` en la raíz, añadirlos al OpenAPI y dejar `/salud`/`listo` para T020; `.env` local ignorado y pruebas sin credenciales versionadas | 4/4 contenedores `healthy`, 3/3 pruebas, `rtm-audit` 0 errores |
| PL-04 | Modelo de dominio DDD, persistencia async, puertos/repositorios, seed y pruebas de C4 | `registrar_ejecucion(rubro, valor)` no podía cumplir INV-CON-03 sin la fecha del Soporte; el NIT 900.123.456-6 solo valida con pesos de izquierda a derecha; `Gasto.anular` no puede mutar Convenio por ser otro agregado; `create_all` no crea esquemas | Se añadió `fecha_soporte` obligatoria y `es_administrativo`; se fijó el algoritmo del DV y se probó; la anulación emite evento y el caso de uso libera el saldo; `crear_esquema` crea los siete esquemas y pgvector | 43/43 pruebas, 19 tablas en `\dt`, seed con saldos coherentes, `ruff` limpio y `rtm-audit` 0 errores |
| PL-05 | API C5 de donantes, convenios, gastos, confirmación, anulación y auditoría | "Crear desde soporte ya cargado" no define una ruta distinta del multipart de `POST /gastos`; NFR-11 exige exactamente 10/40 con 50 concurrentes mientras AD-06 fija 3 reintentos; la auditoría debía ser middleware y a la vez transaccional | Se respetó el contrato multipart; el middleware serializa mutaciones por organización y es dueño de la sesión/commit, con `version` optimista y 3 reintentos para conflicto entre procesos; el agente recibe solo lectura y `gastos:propose` | `pytest -q` 67 passed; concurrencia 10 aceptadas/40 `SOBRE_EJECUCION`; `ruff` limpio; `rtm-audit` 0 errores; `/docs` 200 con 13 rutas |
| PL-07 | Consulta normativa C7 con corpus versionado, citas verificables y SinFundamento | La misión pedía `POST /asistente/consulta` y un umbral configurable; el contrato fija `POST /consultas-normativas` y el umbral exacto 0,750; `text-embedding-004` devuelve 404 en la cuenta; `corpus_fragmentos` no existe en `data-model.md` | Se preguntó y se acordó respetar el contrato y la invariante; la configurabilidad se prueba parametrizando el recuperador; se usó `gemini-embedding-001` con 768 dimensiones y `normativa.fragmentos`; la página se conserva en `seccion` | `pytest -q` 96 passed/1 skipped; ingesta real de 3 documentos y reingesta idempotente; 9 consultas reales con cita y P95 4.285,42 ms; 4 preguntas fuera del corpus SinFundamento; `ruff` limpio; `rtm-audit` 0 errores |
| PL-08 | Frontera MCP C8 con 5 herramientas y agente que solo propone | El contrato no definía `POST /asistente/flujo`; el API no tenía `POST /informes`; el agente no podía confirmar por MCP y el puerto estaba en 9000; la autenticación del prototipo es por cabeceras, no JWT | Se añadió primero el contrato OpenAPI del flujo y de la identidad MCP; se implementó el Informe RF-11 que consume la tool; el agente usa el token de servicio y recibe 403 al confirmar; un cliente humano con `X-Actor-Tipo: Humano` y `gastos:write` sí hereda `SOBRE_EJECUCION`; puerto 8001 y stdio con logs a stderr | `pytest -q` 110 passed/1 skipped; `ruff` limpio; 5 herramientas reales por streamable-http y stdio; `registrar_gasto` real devuelve Propuesto; `generar_informe` real devuelve PDF %PDF; `SOBRE_EJECUCION` real por MCP con saldo intacto; `rtm-audit` 0 errores |
| PL-09 | Informe PDF para el donante y cuatro pantallas mínimas C9 | La misión fija `POST /convenios/{id}/informes`, pero el contrato de C8 solo tenía `POST /informes`; el PDF no incluía ESAL, donante, rubro por línea, totales por rubro ni porcentaje administrativo; la SPA era un esqueleto y el prototipo autentica por cabeceras, no JWT | Se añadió el recurso anidado al contrato antes del código y se mantuvo `/informes`; se extendió el puerto del PDF con ESAL, donante, monto y administrativo calculado a la fecha de corte; se implementaron cuatro pantallas React con Problem Details y una prueba Vitest; se documentó la identidad de demostración | `docker compose up -d --build` con api/mcp/web healthy; `pytest -q` 112 passed/1 skipped; `npm test` 3 passed; `npm run build` OK; PDF de 1 página con total `500.000,00`, suma de líneas y base `500000.00`; `generar_informe` MCP real con PDF base64; `rtm-audit` 0 errores |
| PL-10 | Skill de arquitectura `arch-guard` (B1–B6) y cierre de brechas B2/B3/B5/B6 | Las reglas literales no se cumplían: 8 routers importaban infrastructure, `asesoria_normativa` importaba `google-genai`, faltaban `/salud`, `/listo` y `/gastos/{id}/extraccion`, y B6 no definía tablas globales; la primera versión de la Skill dio 29 falsos positivos de B5 y su chequeo de consultas B6 no inspeccionaba cadenas `select().where()` | Se preguntó y se acotó B2/B3/B5/B6; se refactorizaron los routers a `api/composition.py`, se implementaron los 3 endpoints y se corrigió el AST de B5/B6; las mutaciones M1–M4 y M3-bis validan cada regla | `arch_guard.py` 0 violaciones; `ruff` limpio; `pytest -q` 113 passed/1 skipped; M1/B1, M2/B5, M3/B6, M4/B4 y M3-bis/B6 con `exit 1`; `rtm-audit` 0 errores |
| PL-12 | Medición reproducible de NFR con carga real, concurrencia, 503 del LLM y 20 consultas al asistente (C12) | El seed masivo violó la FK `convenios.donante_id` por orden de inserción; la primera corrida de carga terminó pero falló al imprimir una ruta relativa; NFR-01 pide 10 min y la misión 60 s; NFR-02 pide 2 RPS y la muestra debía llevar pausas; el corpus local no tenía embeddings y degradó a léxico; el primer token no es observable | Se ordenaron los `flush` por dependencia física; se corrigieron las rutas de salida y se repitió la carga tras re-sembrar; se preguntó y se acordó 5 % de confirmaciones y ciclar las 14 preguntas de referencia a 20; se ejecutó primero 60 s y luego la ventana completa de 600 s con 1 % de confirmaciones; se añadió corrida simulada de orquestación y se documentó el límite del primer token | `seed_carga` 50/100/500; carga de 10 min 20,00 RPS, P95 32,38 ms, P99 79,61 ms, 0 % 5xx; carga de 60 s 20,01 RPS, P95 65,62 ms; NFR-11 10/40 `SOBRE_EJECUCION`; NFR-06 esperas 1,009/2,015/4,007 s y circuito 29,998 s; NFR-02 real P95 3.510,58 ms/P99 6.520,83 ms; `pytest` 113 passed/1 skipped; `ruff` limpio; `rtm-audit` 0 errores; `arch-guard` 0 violaciones |
| PL-14 | Ajustar el informe a la especificación de 6 secciones exactas y a 21 páginas (portada incluida) | La especificación decía «7 secciones» y listaba 6; pedía nombres completos y correos que no hay en el repo; pedía PDF, que en la misión anterior se prohibió generar; el límite decía 20 y 25 | Se preguntó: la séptima es un error, el límite es 21 páginas en total, el PDF lo exporta el equipo en Word; nombres y correos quedaron en blanco; se recortó 5.780 palabras, se quitaron subsecciones no pedidas y se redujeron figuras | 6 títulos exactos más «Fuentes»; 17 tablas; 5.780 palabras; estimación de 16 a 18 páginas sin medir; 0 avisos de pypandoc; `--verificar` CORRECTO |
| PL-13 | Consolidar el E2 en `grupo-3-e2.docx`: secciones 01 a 07, figuras, plantilla de estilos y build sin PDF | Faltaban correos y usuarios de GitHub, el membrete con profesores y el diagrama LangGraph del E1; el modelo cerrado (2.5 Flash) no coincidía con el código (3.5 Flash-lite); `npx` no estaba disponible (Node ausente); mermaid.ink devuelve JPEG y rechaza parámetros; la primera figura 5 describía una extracción asíncrona que el código no hace | Se preguntó al responsable: usuarios en blanco, sin correos, membrete verificable, modelo vigente 3.5 Flash-lite y LangGraph citado como fuente externa; conversión a PNG; figura 5 reescrita tras leer `gastos.py`; hallazgos con ruta y línea en `06-limitaciones.md` | 18 tablas, 7.507 palabras, 6 figuras embebidas, 7 títulos H1 en orden, 0 avisos de pypandoc; `pytest` 113 passed/1 skipped; `arch-guard` 0; `bdd_pytest_sync --strict` exit 0; `rtm-audit` 0 errores; compose healthy; sin PDF |
| PL-14 | README ejecutable y prueba de reproducibilidad en clon limpio (C14) | El quickstart seguía con JWT, `GOOGLE_API_KEY`, `LLM_PROVIDER`, `infra/docker-compose.yml`, `scripts/seed/seed_demo.py` y k6; Compose no ejecutaba seed ni corpus; sin `GEMINI_API_KEY` no se activaba el modo simulado; el seed/ingesta sustituían `@db` por `localhost` dentro de Docker; la SPA publicaba 8080; la CLI MCP no aceptaba opciones después del subcomando; PowerShell 5.1 perdía las comillas de `--args`; `$convenio` y `$CONVENIO` colisionan en PowerShell; `factura-transporte.pdf` no existía; la auditoría de `proponer_imputacion` cuelga de `PropuestaExtraccion`, no de `Gasto` | Se corrigió el código antes de documentar: servicio `init` idempotente, fallback simulado sin clave, helper de URL para host/Docker, puerto 5173, opciones MCP en ambos órdenes y `--args-file`; el recorrido usa `$convObj`/`$CONVENIO`, `factura-transporte.jpg` y consulta la norma con una pregunta de margen amplio; se verificó todo desde un clon limpio real | Clon limpio `1cd5634`: `init` exit 0, 3 documentos/8 fragmentos en simulado, 4 servicios healthy, web 5173; 10/10 pasos (Propuesta con confianza, `SOBRE_EJECUCION` 409, norma `Fundamentada` 1.0, fuera del corpus `SinFundamento`, PDF `%PDF`, MCP Propuesto, auditoría Humano/Agente); `pytest` 116 passed/1 skipped (48,43 s); `arch-guard` 0; `bdd-pytest-sync --strict` 24/24; `rtm-audit` 0; `npm test` 3/3 (52 s); carga 20,007 RPS, P95 118,14 ms, P99 614,27 ms, 0 % 5xx. En el repo original: `pytest` 116/1, Gemini real 1 passed, `ruff` limpio |

## 2. Sesiones

### Sesión IA — gobernanza del Entregable 2 y especificación 007

**PL-01 — Gobernanza E2 y especificación del prototipo**

- **Fecha:** 2026-12-06
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en documentos + rol con restricciones.
- **Prompt (resumen):**
  > "Sube la constitución a 1.1.0 y añade cinco reglas sin renumerar los seis
  > principios: generación con IA y evidencia en `evidence/e2/`, contratos
  > primero, fronteras entre contextos y acceso solo por MCP, pruebas
  > trazables a RF/NFR y medición reproducible de NFR. Luego ejecuta
  > `/speckit.specify` para el prototipo funcional de FinancIA: implementa y
  > traza RF-01..RF-15 y NFR-01..NFR-11 sin crear requisitos nuevos, con los
  > actores, historias, fuera de alcance, supuestos y restricciones dados."
- **Qué falló o quedó ambiguo:** el repositorio solo contenía el Entregable 1;
  no existían `specs/007-prototipo-financia/plan.md`, `data-model.md`,
  `contracts/` ni `tasks.md`, ni `docs/e2/DECISIONES.md`. Además, el umbral RAG
  de 0,75 tenía dos lecturas: "por debajo es SinFundamento" (implica ≥ 0,75
  fundamenta) e INV-NOR-01 "si ningún fragmento supera 0,75" (implica > 0,75).
- **Refinamiento:** se respetó el orden de fuente de verdad y se aplicó
  INV-NOR-01: un Fragmento fundamenta solo si su puntaje supera 0,75; el borde
  exacto 0,75 se documentó como caso límite. No se inventaron endpoints,
  tablas ni umbrales: el spec se limita a los RF/NFR, agregados, invariantes y
  glosario versionados.
- **Verificación:** `rtm-audit` sin `--write` → 0 errores, 15 RF + 11 NFR, 42
  escenarios, cobertura 100 %. Script de contraste contra los YAML → RF 15/15,
  NFR 11/11, INV 12/12, sin identificadores inventados y 0 marcadores de
  aclaración. `git diff --name-only -- docs/specs/sdd docs/specs/features` →
  vacío.
- **Artefacto:** `.specify/memory/constitution.md` (1.1.0),
  `specs/007-prototipo-financia/spec.md`,
  `specs/007-prototipo-financia/checklists/requirements.md` y
  `docs/specs/prompt-logbook-2.md`.

---

### Sesión IA — diseño técnico del prototipo 007

**PL-02 — Diseño técnico del prototipo con spec-kit**

- **Fecha:** 2026-12-06
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en la fuente de verdad + planificación
  spec-kit + razonamiento estructurado sobre contratos.
- **Prompt (resumen):**
  > "Ejecuta `/speckit.plan` para la plataforma operativa de FinancIA:
  > monolito modular de seis bounded contexts sobre FastAPI, PostgreSQL 16 con
  > pgvector, React y MCP; Gemini 2.5 Flash detrás de `LLMProvider` con
  > adaptador simulado. Cubre RF-01..RF-15 y NFR-01..NFR-11 con metas NFR-01,
  > NFR-06 y NFR-11. Genera `data-model.md` con ER Mermaid, `contracts/` con
  > OpenAPI, 5 herramientas MCP y eventos, `quickstart.md` de 10 pasos y una
  > tabla de trazabilidad. Luego ejecuta `/speckit.tasks` y
  > `/speckit.analyze`, corrige lo reportado y crea
  > `docs/e2/DECISIONES.md` con AD-01..AD-06. No implementes código."
- **Qué falló o quedó ambiguo:** (1) US7.2 habla de "una herramienta MCP que
  confirma", pero las cinco herramientas fijas no incluyen `confirmar_gasto` y
  el agente no puede confirmar; (2) NFR-06 exige aviso ≤ 1.000 ms, pero la
  extracción es asíncrona y no se definía cómo se avisa; (3) RF-11 no define si
  el corte filtra por fecha del Soporte o de Confirmación; (4) no existían
  `plan.md`, `data-model.md`, `contracts/`, `quickstart.md`, `tasks.md` ni
  `docs/e2/DECISIONES.md`; (5) NFR-06 y NFR-10 se medían solo con pytest, no
  con un script en `scripts/` como exige E2-05; (6) los permisos no estaban
  declarados por operación en OpenAPI.
- **Refinamiento:** se mantuvieron exactamente cinco herramientas MCP;
  `registrar_gasto` acepta `confirmar=true` solo con scope humano
  `gastos:write` y el agente recibe 403, preservando la confirmación humana.
  Se documentó R-19 (aviso asíncrono con polling ≤ 1 s) y R-18 (corte por
  `fecha_soporte` y saldos históricos). Se crearon `SaldoInforme`, los
  snapshots de Soporte en `LineaInforme`, `scripts/resilience/nfr06_llm.py` y
  `scripts/security/nfr10_aislamiento.py`, y `x-permisos` en 21 operaciones.
  Se corrigió el orden de tareas de migración/RLS y se cambió el respaldo a
  Python para el target Linux.
- **Verificación:** `rtm-audit` → 0 errores, 15 RF + 11 NFR, 42 escenarios,
  cobertura 100 %. `openapi.yaml` con `yaml.safe_load` → OpenAPI 3.1.0, 19
  rutas, 32 esquemas. Tabla de trazabilidad → 15/15 RF. `tasks.md` → 146 tareas
  con 0 errores de formato y 28/28 campos restringidos citados. Secretos → 0.
  `git diff -- docs/specs/sdd docs/specs/features` → vacío. Evidencia completa
  en `evidence/e2/pl-02-plan.md`.
- **Artefacto:** `specs/007-prototipo-financia/{plan.md,research.md,data-model.md,quickstart.md,tasks.md}`,
  `specs/007-prototipo-financia/contracts/{openapi.yaml,mcp-tools.md,eventos.md}`,
  `docs/e2/DECISIONES.md`, `evidence/e2/pl-02-plan.md` y esta entrada.

---

### Sesión IA — esqueleto ejecutable del sistema (C3)

**PL-03 — Esqueleto ejecutable con API, MCP, SPA y PostgreSQL/pgvector**

- **Fecha:** 2026-12-06
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en la fuente de verdad + implementación
  incremental + verificación real en contenedores.
- **Prompt (resumen):**
  > "Implementa C3: estructura `src/financia/{api,contexts,shared}`,
  > `src/financia_mcp`, `web`, `tests`, `scripts`, `corpus` y `skills`;
  > `settings` con `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`,
  > `FINANCIA_SERVICE_TOKEN`, `LOG_LEVEL` y `RAG_UMBRAL=0.75`; logging JSON con
  > `request_id`/`trace_id`; Problem Details centralizado; `/health` y `/ready`;
  > Compose con `db`, `api`, `mcp`, `web`; Dockerfile por servicio,
  > `.env.example`, `.dockerignore`, `scripts/seed.py`, `wait_for_db.py` y
  > `tests/test_smoke.py`. No implementes lógica de negocio."
- **Qué falló o quedó ambiguo:** la misión exigía `GET /health` y `GET /ready`
  en la raíz, mientras que `contracts/openapi.yaml`, `plan.md` y `tasks.md`
  T020 definían `GET /api/v1/salud` y `GET /api/v1/listo` (con campo `llm`).
  Además no existía `.env` local y la comprobación de pgvector en readiness no
  estaba detallada.
- **Refinamiento:** se detuvo la implementación y se preguntó al responsable;
  se acordó implementar `/health` y `/ready` en la raíz como sondas de
  plataforma, añadirlas al OpenAPI con `servers` de raíz y dejar `/salud` y
  `/listo` para T020. `/ready` comprueba `SELECT 1` y la extensión `vector`.
  Las pruebas leen `DATABASE_URL` del `.env` local y sustituyen el host `db`
  por `localhost`, sin versionar credenciales. El servidor MCP se levanta con
  `FastMCP` y cero herramientas; las cinco herramientas quedan para US7.
- **Verificación:** `docker compose up --build -d` → 4/4 contenedores
  `healthy`; `Invoke-RestMethod /health` → `{"estado":"ok"}`; `/ready` →
  `{"estado":"listo","baseDatos":"ok","pgvector":"ok"}`; log JSON con
  `request_id`; `pytest tests/test_smoke.py -q` → 3 passed, 1 warning;
  `rtm-audit --write` → 0 errores, 15 RF + 11 NFR, 42 escenarios; `docker
  compose down` → contenedores eliminados. Evidencia completa en
  `evidence/e2/pl-03-c3-esqueleto.md`.
- **Artefacto:** `docker-compose.yml`, `Dockerfile.{api,mcp,web}`,
  `.dockerignore`, `.env.example`, `requirements*.txt`, `pyproject.toml`,
  `src/financia/**`, `src/financia_mcp/**`, `web/**`, `tests/**`, `scripts/**`,
  `infra/postgres/init.sql`, `corpus/README.md`, `skills/README.md`,
  `specs/007-prototipo-financia/contracts/openapi.yaml` y esta entrada.

---

### Sesión IA — modelo de dominio y persistencia (C4)

**PL-04 — Modelo DDD y persistencia fiel a los seis contextos**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en la fuente de verdad + DDD táctico +
  implementación incremental + verificación real contra PostgreSQL.
- **Prompt (resumen):**
  > "Implementa C4: seis contextos con `domain/application/infrastructure`;
  > objetos de valor Dinero, NIT, PeriodoVigencia, Imputacion, Confianza,
  > EstadoGasto y EstadoRespuesta; agregados con las invariantes INV-xxx en el
  > docstring; persistencia SQLAlchemy 2 async según `data-model.md` con
  > `organizacion_id`, `Numeric(14,2)`, UK de NIT por organización, índice de
  > Rubro y `version` en Convenio; repositorios como puertos y adaptadores;
  > `scripts/seed.py` con una ESAL, dos Donantes, dos Convenios, cuatro Rubros
  > y un Gasto Confirmado; pruebas de NIT, Dinero, topes, sobre-ejecución,
  > vigencia, límite administrativo, anulación y conflicto de versión. Corre
  > `pytest -q` y `psql -c '\dt'` y pega la salida real."
- **Qué falló o quedó ambiguo:** (1) la firma pedida
  `Convenio.registrar_ejecucion(rubro, valor)` no permite aplicar INV-CON-03,
  que compara la fecha del Soporte con la vigencia; (2) el NIT de ejemplo
  900.123.456-6 solo es válido si los pesos 3,7,13,17,19,23,29,37,41 se aplican
  de izquierda a derecha; (3) `Gasto.anular` no puede descontar el Rubro porque
  Convenio es otro agregado y otro contexto; (4) `create_all` no crea los
  esquemas `identidad`, `fondos`, `ejecucion`, `asistencia`, `normativa`,
  `rendicion` ni `shared`; (5) `Imputacion` guarda el código de Rubro, pero la
  tabla `gastos` solo guarda `rubro_id`.
- **Refinamiento:** se añadió `fecha_soporte: date` obligatoria y
  `es_administrativo: bool` a `registrar_ejecucion`; se documentó y probó el
  algoritmo del DV que valida el NIT de ejemplo; `Gasto.anular` emite
  `GastoAnulado` y el caso de uso llama `Convenio.liberar_ejecucion`, con
  prueba de saldo restituido; `crear_esquema` crea los siete esquemas y la
  extensión `vector` antes de `create_all`; se añadió el puerto `RubroResolver`
  y su adaptador para reconstruir la Imputación sin importar `domain` ni
  `application` de GestionFondos. La versión de Convenio la incrementa el
  repositorio en el `UPDATE` condicional (AD-06). No se modificaron los YAML ni
  los `.feature`.
- **Verificación:** `pytest -q` → **43 passed, 1 warning**; `ruff check src
  tests scripts` → **All checks passed**; `python scripts/seed.py` → 2 Donantes,
  2 Convenios, 4 Rubros y 1 Gasto Confirmado; `psql -c "\dt"` → **19 tablas** en
  siete esquemas; saldos → MAT 60.000.000,00 con 1.500.000,00 ejecutado y
  58.500.000,00 disponible, TRA 40.000.000,00 disponible; `rtm-audit --write` →
  0 errores, 15 RF + 11 NFR, 42 escenarios y 100 % de cobertura. Evidencia
  completa en `evidence/e2/pl-04-c4-dominio.md`.
- **Artefacto:** `src/financia/shared/domain/{dinero,nit,ids}.py`,
  `src/financia/shared/infrastructure/{orm,models,schema}.py`,
  `src/financia/contexts/*/{domain,application,infrastructure}/**`,
  `scripts/seed.py`, `tests/unit/**`, `tests/integration/**`,
  `tests/conftest.py`, `requirements.txt`, `requirements-dev.txt`,
  `pyproject.toml` y esta entrada.

---

### Sesión IA — API de los casos de uso centrales (C5)

**PL-05 — API de donantes, convenios, gastos, confirmación, anulación y auditoría**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en la fuente de verdad + TDD de integración +
  verificación real contra PostgreSQL y un proceso Uvicorn.
- **Prompt (resumen):**
  > "Implementa C5: endpoints de `contracts/openapi.yaml` para RF-01, RF-02,
  > RF-06, RF-07, RF-13, RF-14 y RF-15; autenticación de desarrollo por
  > `X-User-Id`, `X-Organizacion-Id` y token de servicio para MCP; toda consulta
  > filtra por organización y una prueba demuestra NFR-10; confirmación en una
  > sola transacción con vigencia, saldo, límite administrativo, `version`
  > optimista y evento `GastoConfirmado`; Problem Details con los códigos del
  > glosario; middleware de auditoría con quién, cuándo, qué cambió y la
  > propuesta del agente; pruebas de flujo feliz, errores, idempotencia y 50
  > confirmaciones concurrentes con exactamente 10 aceptadas. Corre `pytest -q`
  > y muestra `/docs`."
- **Qué falló o quedó ambiguo:** (1) la misión dice "crear desde soporte ya
  cargado", pero el contrato solo define `POST /gastos` como multipart con el
  archivo en la misma petición; (2) NFR-11 exige exactamente 10 aceptadas y 40
  rechazadas con 50 concurrentes, mientras AD-06 fija tres reintentos y un 409
  `CONFLICTO_CONCURRENCIA` si persiste; con solo tres reintentos el resultado
  depende del planificador; (3) la auditoría debía ser un middleware y, a la
  vez, escribirse en la misma transacción que el cambio de negocio; (4) el
  agente no puede recibir `gastos:write`, pero sí necesita leer y proponer.
- **Refinamiento:** se respetó el multipart del contrato y no se inventó una
  ruta de soportes. El `AuditoriaMiddleware` crea la sesión del request, toma un
  lock `asyncio` por organización para serializar mutaciones en el proceso,
  anexa el `RegistroAuditoria` y confirma la transacción; el cambio, el outbox y
  la bitácora quedan juntos. El bloqueo optimista por `version` se conserva y el
  adaptador reintenta 3 veces con backoff 10/20/40 ms para conflictos entre
  procesos. El token de servicio resuelve `actorTipo=Agente` con scopes de
  lectura y `gastos:propose`; `gastos:write` exige humano. La idempotencia usa
  `shared.idempotency_keys` y devuelve la respuesta original o 409
  `RECURSO_DUPLICADO`. La propuesta del agente se incluye en `cambios.propuesta`
  cuando el Gasto la tiene.
- **Verificación:** `pytest -q` → **67 passed, 1 warning**; la suite de
  concurrencia obtuvo **10 respuestas 200 y 40 respuestas 409
  `SOBRE_EJECUCION`**, saldo final `10000000.00`, versión 10 y 10 eventos
  `GastoConfirmado`; `ruff check src tests scripts` → **All checks passed**;
  `rtm-audit` → **0 errores**, 15 RF + 11 NFR, 42 escenarios y 100 % de
  cobertura; Uvicorn real → `/docs` 200 con las 11 rutas de negocio y `/health`
  y `/ready`; `git diff -- docs/specs/sdd docs/specs/features` → vacío.
  Evidencia completa en `evidence/e2/pl-05-c5-api.md`.
- **Artefacto:** `src/financia/api/{app,deps,middleware,composition,serializers}.py`,
  `src/financia/api/routers/{donantes,convenios,gastos,auditoria}.py`,
  `src/financia/api/schemas/{common,donantes,convenios,gastos,auditoria}.py`,
  `src/financia/contexts/gestion_fondos/application/{registrar_donante,registrar_convenio}.py`,
  `src/financia/contexts/ejecucion_gastos/application/{registrar_gasto,confirmar_gasto,anular_gasto}.py`,
  `src/financia/contexts/identidad_auditoria/application/consultar_auditoria.py`,
  `src/financia/shared/infrastructure/{idempotency,outbox}.py`,
  `tests/integration/test_c5_*.py`,
  `tests/concurrency/test_nfr11_confirmaciones.py`,
  `evidence/e2/pl-05-c5-api.md` y esta entrada.

---

### Sesión IA — Extracción asistida con Gemini (C6)

**PL-06 — Extracción multimodal, propuesta sin confirmar y resiliencia NFR-06**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en la fuente de verdad + puerto/adaptadores
  (anticorrupción LLM) + TDD con adaptador simulado + verificación real de
  resiliencia contra un proveedor 503.
- **Prompt (resumen):**
  > "Implementa C6: puerto `LLMProvider` en AsistenciaIA con
  > `GeminiAdapter` (google-genai, `GEMINI_MODEL`) y `SimulatedAdapter`
  > determinista activado por `LLM_MODE=simulated`; extracción multimodal de
  > proveedor, NIT, fecha, valor e ítems con confianza por campo y salida
  > Pydantic; si el JSON no valida, reintenta una vez con instrucción de
  > corrección y registra el fallo; prompt versionado en
  > `prompts/extract_v1.md` con hash y caché por SHA-256; timeout, 3 reintentos
  > de 1/2/4 s, circuit breaker 5 fallos/60 s abierto 30 s y aviso en menos de
  > 1 s; `POST /soportes` y `POST /gastos/{id}/propuesta` sin confirmar;
  > pruebas unitarias con simulador, integración real marcada y prueba 503.
  > Corre `pytest -q` y pega la evidencia real."
- **Qué falló o quedó ambiguo:** (1) la misión pide `POST /soportes` y
  `POST /gastos/{id}/propuesta`, pero el OpenAPI versionado solo definía
  `POST /gastos` y `POST /gastos/{gastoId}/extraccion`; (2) AD-02 y el plan
  usan `LLM_PROVIDER`, mientras la misión fija `LLM_MODE`; (3) `POST /soportes`
  no puede crear un Soporte huérfano porque `data-model.md` exige
  `soportes.gasto_id` no nulo; (4) el SDD no define el algoritmo para elegir
  Rubro cuando el Gasto no lo trae; (5) no hay `GEMINI_API_KEY` ni cuota en el
  entorno, por lo que la prueba real no podía ejecutarse.
- **Refinamiento:** se actualizó **primero** `contracts/openapi.yaml` con las
  dos rutas nuevas y se conservaron las rutas de C5, respetando E2-02. Se
  adoptó `LLM_MODE` como variable de selección y se mantuvo el modo simulado
  solo por configuración, nunca como fallback. `POST /soportes` reutiliza el
  multipart de `POST /gastos` y crea el Gasto Propuesto con su Soporte. La
  selección de Rubro es determinista: respeta el Rubro del Gasto; si falta,
  toma el primero con saldo suficiente y, si ninguno alcanza, el de mayor
  saldo sin afirmar un saldo resultante. El hash del prompt se calcula en
  ejecución y se registra en la evidencia; la Propuesta guarda
  `extraccion@1.0.0` en `versionPrompt`. La prueba real quedó marcada
  `llm_real` y se omitió limpiamente por falta de clave.
- **Verificación:** `pytest -q` → **81 passed, 1 skipped, 1 warning**;
  `ruff check src tests scripts` → **All checks passed**; `rtm-audit --write`
  → **0 errores**, 15 RF + 11 NFR, 42 escenarios, 100 % de cobertura;
  `scripts/resilience/nfr06_llm.py` → esperas `[1,2,4]`, 4 llamadas iniciales,
  quinto fallo abre el circuito, aviso **0,921 ms**; la prueba real Gemini se
  omitió por falta de `GEMINI_API_KEY`. Evidencia completa en
  `evidence/e2/pl-06-c6-llm.md` y `evidence/e2/llm-calls.jsonl`.
- **Artefacto:** `prompts/extract_v1.md`,
  `src/financia/contexts/asistencia_ia/application/{llm_contracts,llm_errors,extraer_soporte,proponer_imputacion,ports}.py`,
  `src/financia/contexts/asistencia_ia/infrastructure/{gemini_provider,simulated_provider,resilient_provider,circuit_breaker,extraction_cache,llm_log,prompt_loader}.py`,
  `src/financia/api/{app,composition,deps,serializers}.py`,
  `src/financia/api/routers/{gastos,soportes}.py`,
  `src/financia/api/schemas/gastos.py`,
  `src/financia/shared/{domain/errors,infrastructure/config}.py`,
  `specs/007-prototipo-financia/contracts/openapi.yaml`,
  `scripts/resilience/nfr06_llm.py`,
  `tests/unit/test_c6_simulated_llm.py`,
  `tests/resilience/test_nfr06_llm.py`,
  `tests/integration/test_c6_{soportes_propuesta,llm_real}.py`,
  `tests/fixtures/soportes/*`,
  `evidence/e2/{pl-06-c6-llm.md,llm-calls.jsonl}` y esta entrada.

**PL-07 — Consulta normativa con citas verificables (C7)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en la fuente de verdad + puerto/adaptadores
  (embeddings y LLM) + TDD con recuperación léxica determinista y corrida real
  contra Google AI Studio.
- **Prompt (resumen):**
  > "Implementa C7: corpus versionado con apartes del Estatuto Tributario
  > (arts. 19, 356-2, 356-3 y 364-5) y una guía DIAN; ingesta idempotente con
  > chunking por artículo, embeddings de Google AI Studio y tabla pgvector;
  > degradación registrada a búsqueda léxica si el embedding falla; recuperación
  > con umbral 0,75, SinFundamento sin conclusión y citas con documento, versión
  > y artículo; versionado que conserva la versión citada; endpoint con
  > streaming opcional apagado por defecto y latencia por etapa; 10 preguntas
  > dentro, 4 fuera y prueba de umbral configurable. Corre `pytest -q`, tres
  > consultas reales con citas y pega el P95."
- **Qué falló o quedó ambiguo:** (1) la misión pedía
  `POST /asistente/consulta`, pero el OpenAPI, `plan.md`, `data-model.md` y la
  herramienta MCP fijaban `POST /consultas-normativas`; (2) la misión pedía un
  umbral configurable, mientras INV-NOR-01, el `CHECK umbral_relevancia = 0.750`
  y `RAG_UMBRAL` lo fijan exacto; (3) `text-embedding-004` (T094) ya no existe
  en Google AI Studio; (4) la misión habla de `corpus_fragmentos` y de página,
  pero el modelo solo tiene `normativa.fragmentos` y `seccion`; (5) el corpus
  oficial no está en el repositorio y hubo que curar texto público real.
- **Refinamiento:** se preguntó y se acordó respetar el contrato
  `/consultas-normativas` y la invariante 0,750. La prueba de configurabilidad
  parametriza `seleccionar_por_umbral` (0,75 vs 0,90) sin alterar la Consulta
  emitida. Se usó `gemini-embedding-001` con 768 dimensiones, verificado contra
  la API real, y `EmbeddingProvider` con adaptador real y modo simulado que
  fuerza la degradación léxica registrada. Se reutilizó `normativa.fragmentos`
  con `vector(768)` e índice HNSW; la página se guarda como `…; p. N` dentro de
  `seccion`. El corpus se curó desde `estatuto.co` y la compilación oficial de
  la DIAN (Resolución 227 de 2025, Capítulo 6), con SHA-256 y versión por
  documento. El streaming se declaró primero en el OpenAPI
  (`ConsultaNormativaCreate.stream`, `text/event-stream`) y quedó apagado por
  defecto.
- **Verificación:** `pytest -q` → **96 passed, 1 skipped, 1 warning**;
  `ruff check src tests scripts` → **All checks passed**; `rtm-audit --write` →
  **0 errores**, 15 RF + 11 NFR, 42 escenarios, 100 % de cobertura; ingesta real
  → **3 documentos, 8 fragmentos, degradado=False** y segunda corrida
  **0 nuevos / 3 omitidos**; corrida real de 3 preguntas × 3 repeticiones →
  **9/9 Fundamentadas con Cita**, P95 total **3.753,06 ms**, P95 recuperación
  **1.433,51 ms**, P95 generación **2.851,91 ms**; 4 preguntas fuera del corpus
  con embeddings reales → **SinFundamento, 0 citas**, mejor puntaje ≤ 0,6835.
  Evidencia en `evidence/e2/{pl-07-c7-rag.md,pl-07-consultas.json,pl-07-fuera-corpus.json}`.
- **Artefacto:** `corpus/{README.md,estatuto_tributario_art_19.md,estatuto_tributario_arts_356-2_356-3_364-5.md,guia_dian_sie_rte.md}`,
  `prompts/normativa_v1.md`, `scripts/{ingest_corpus.py,rag/consultas_demo.py}`,
  `src/financia/contexts/asesoria_normativa/application/{ports,lexico,rag_errors,indexar_corpus,responder_consulta}.py`,
  `src/financia/contexts/asesoria_normativa/infrastructure/{corpus_loader,embeddings,rag_repository,generacion,normativa_prompt,repositories}.py`,
  `src/financia/api/{app,composition,deps,serializers}.py`,
  `src/financia/api/routers/normativa.py`,
  `src/financia/api/schemas/normativa.py`,
  `src/financia/shared/infrastructure/config.py`,
  `specs/007-prototipo-financia/contracts/openapi.yaml`,
  `tests/{unit,integration}/test_c7_*.py`,
  `tests/integration/c7_helpers.py`,
  `tests/fixtures/preguntas_normativas.py`,
  `evidence/e2/pl-07-*` y esta entrada.

---

**PL-08 — Frontera MCP y agente que solo propone (C8)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; modelo DeepSeek V4.1
  Flash 1017)
- **Técnica:** contexto anclado en la fuente de verdad + contratos primero +
  puertos/adaptadores + TDD de contrato con cliente MCP real y transporte HTTP
  simulado.
- **Prompt (resumen):**
  > "Implementa C8: servidor MCP en `src/financia_mcp` con SDK Python `mcp`,
  > streamable-http en 8001 y stdio; exactamente 5 herramientas del contrato
  > (`registrar_gasto`, `consultar_saldo_rubro`, `listar_gastos`,
  > `generar_informe`, `buscar_normativa`) que llaman al API con
  > `FINANCIA_SERVICE_TOKEN` y las cabeceras de organización y usuario, sin
  > abrir PostgreSQL y devolviendo los mismos Problem Details. Agente en
  > `contexts/asistencia_ia/application/flujo.py` como máquina de estados
  > explícita (leer soporte, extraer, proponer, verificar saldo, pedir
  > confirmación humana), testeable sin LLM y expuesto en
  > `POST /asistente/flujo`. Añade pruebas de contrato, levanta el servidor y
  > llama de verdad a las 5 herramientas."
- **Qué falló o quedó ambiguo:** (1) el contrato OpenAPI no definía
  `POST /asistente/flujo` ni un esquema de identidad MCP; (2) el API no tenía
  implementado `POST /informes` (US6), necesario para `generar_informe`;
  (3) el servidor MCP estaba en el puerto 9000 y sin herramientas; (4) la
  autenticación del prototipo es por cabeceras (`X-Organizacion-Id`,
  `X-User-Id`, `X-Actor-Tipo`, `X-Scopes`), no JWT; (5) `SCOPES_AGENTE` no
  incluía `informes:generate`, aunque el contrato sí; (6) el logging JSON
  escribía a stdout y corrompía stdio.
- **Refinamiento:** se añadió primero el contrato del flujo y sus esquemas a
  `contracts/openapi.yaml`; se implementó el Informe RF-11 (dominio ya
  existente) con ReportLab, `FuenteInformeAdapter` y el router `/informes`;
  el agente usa `FINANCIA_SERVICE_TOKEN` con scopes de Agente y, si intenta
  `confirmar=true`, recibe `403 SIN_PERMISO` sin llamar al API. Un cliente
  humano con `X-Actor-Tipo: Humano` y `gastos:write` sí llega a la
  Confirmación: se verificó `SOBRE_EJECUCION` real por MCP y el saldo intacto.
  Se añadió `informes:generate` a `SCOPES_AGENTE`, se cambió el puerto a 8001
  y los logs del MCP a stderr. La decisión de máquina de estados frente a
  LangGraph quedó en AD-07 y en el docstring del flujo.
- **Verificación:** `pytest -q` → **110 passed, 1 skipped**; `ruff check src
  tests scripts` → **All checks passed**; `tools/list` real por
  streamable-http → **5 herramientas**; `consultar_saldo_rubro` real →
  `saldoDisponible 58500000.00`; `listar_gastos` real → 1 Gasto;
  `registrar_gasto` real (confirmar=false) → `Propuesto` con propuesta de
  Gemini y `registroAuditoriaId`; `generar_informe` real → PDF `%PDF`,
  `hashPdf` y saldos; `buscar_normativa` real → `SinFundamento` fuera del
  corpus; `registrar_gasto(confirmar=true)` humano real →
  `409 SOBRE_EJECUCION` y saldo 58500000.00 sin cambios; stdio real → 5
  herramientas y saldo. `rtm-audit --write` → **0 errores**. Evidencia en
  `evidence/e2/pl-08-c8-mcp.md`.
- **Artefacto:** `src/financia_mcp/{server,client,auth,config,comun,cli}.py`,
  `src/financia_mcp/tools/*`,
  `src/financia/contexts/asistencia_ia/application/flujo.py`,
  `src/financia/api/{app,composition,deps,serializers}.py`,
  `src/financia/api/routers/{asistente,informes}.py`,
  `src/financia/api/schemas/{asistente,informes}.py`,
  `src/financia/contexts/rendicion_cuentas/application/{ports,generar_informe}.py`,
  `src/financia/contexts/rendicion_cuentas/infrastructure/pdf.py`,
  `scripts/mcp/{demo_herramientas,demo_sobre_ejecucion,verificar_stdio}.py`,
  `tests/{unit,integration,contract}/test_c8_*.py`,
  `specs/007-prototipo-financia/contracts/openapi.yaml`,
  `docs/e2/DECISIONES.md`, esta entrada y `evidence/e2/pl-08-c8-mcp.md`.

---

**PL-09 — Salida para el donante y pantallas mínimas (C9)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; modelo DeepSeek V4.1
  Flash 1017)
- **Técnica:** contexto anclado en la fuente de verdad + contratos primero +
  TDD de integración con PostgreSQL real + verificación visual en navegador.
- **Prompt (resumen):**
  > "Implementa C9: PDF por convenio y fecha de corte con reportlab
  > (encabezado ESAL/convenio/donante, líneas con fecha, proveedor, soporte,
  > rubro y valor, totales por rubro, tope/ejecutado/saldo, porcentaje
  > administrativo, hash del contenido y fecha de emisión); informe inmutable
  > (INV-INF-01); `POST /convenios/{id}/informes`, `GET /informes/{id}/pdf` y
  > la tool MCP `generar_informe` apuntando a ellos. En React, cuatro
  > pantallas (convenios y saldos, detalle con gastos, cargar soporte con
  > propuesta y confirmación con saldo resultante, asistente normativo con
  > citas), cliente Problem Details en español y prueba Vitest de la
  > confirmación. Verifica con `docker compose up --build`, el recorrido de
  > 10 pasos, `pytest -q` y `npm test`, y abre el PDF para contrastar el
  > total con la base."
- **Qué falló o quedó ambiguo:** (1) la misión exigía
  `POST /convenios/{id}/informes`, mientras el contrato de C8 solo definía
  `POST /informes` con `convenioId` en el cuerpo; (2) el PDF existente no
  tenía ESAL, donante, rubro por línea, totales por rubro ni porcentaje
  administrativo, y el hash se guardaba fuera del documento; (3) la base
  local solo tenía un fragmento del corpus, por lo que una pregunta del
  quickstart devolvía `SinFundamento` con 0,68; (4) el quickstart documenta
  JWT y `scripts/seed/seed_demo.py`, pero el prototipo usa cabeceras y
  `scripts/seed.py`; (5) la SPA no tenía autenticación ni cliente HTTP.
- **Refinamiento:** se añadió primero el recurso anidado al OpenAPI y al
  contrato MCP, se conservó `/informes` por compatibilidad y se migró la tool
  `generar_informe`. El puerto `PdfInformePort` recibió ESAL, donante, monto,
  porcentaje y ejecutado administrativo; este último se calcula con las líneas
  confirmadas hasta la fecha de corte. La huella del contenido se calcula
  antes de generar el PDF y se imprime en el cuerpo; el `hash_pdf` sigue
  siendo el SHA-256 del archivo persistido. La SPA usa una identidad de
  demostración editable en `localStorage` (UUID de organización y usuario),
  rutas de React Router, TanStack Query, CSS propio y `fetch` con lectura de
  `application/problem+json`. Para el saldo disponible tras
  `SOBRE_EJECUCION`, la pantalla vuelve a consultar el saldo del rubro y lo
  añade al mensaje. Se ingirió el corpus versionado para la demostración del
  asistente y se usó una pregunta del conjunto etiquetado.
- **Verificación:** `docker compose up -d --build` → api, mcp y web healthy;
  `pytest -q` → **112 passed, 1 skipped**; `npm test` → **3 passed**;
  `npm run build` → **93 módulos, built in 2.12s**; `ruff check src tests
  scripts` → **All checks passed**; `rtm-audit` → **0 errores, 15 RF + 11
  NFR, 42 escenarios, 100 % cobertura**. Recorrido real: donante 201,
  convenio 100.000.000, saldo 60.000.000, soporte 201, propuesta IA con cinco
  campos, confirmación 200 con saldo 39.500.000; los cuatro rechazos
  `SOBRE_EJECUCION`, `FUERA_DE_VIGENCIA`, `LIMITE_ADMINISTRATIVO` y
  `GASTO_CONFIRMADO_INMUTABLE`; informe `total 500000.00` = suma de líneas =
  base; PDF de 1 página, SHA-256
  `7293353c…9a8c`, mismo archivo en la segunda descarga; `generar_informe` MCP
  real con PDF base64 de 4216 bytes; SPA: confirmación de 125.000 con saldo
  39.375.000 y asistente `Fundamentada` con 2 citas. Evidencia en
  `evidence/e2/pl-09-c9-salida-donante.md` y
  `evidence/e2/c9-informe-donante.pdf`.
- **Artefacto:** `src/financia/contexts/rendicion_cuentas/application/{ports,generar_informe}.py`,
  `src/financia/contexts/rendicion_cuentas/infrastructure/pdf.py`,
  `src/financia/api/{app,composition}.py`,
  `src/financia/api/routers/informes.py`,
  `src/financia/api/schemas/informes.py`,
  `src/financia_mcp/tools/generar_informe.py`,
  `specs/007-prototipo-financia/contracts/{openapi.yaml,mcp-tools.md}`,
  `specs/007-prototipo-financia/quickstart.md`,
  `tests/unit/test_c9_pdf_informe.py`,
  `tests/integration/test_c9_informe_donante.py`,
  `tests/contract/test_c8_mcp_tools.py`,
  `web/src/{App.jsx,index.css}`, `web/src/api/{client,errores,formato,identidad}.js`,
  `web/src/components/*`, `web/src/features/{convenios,gastos,normativa}/*`,
  `web/src/tests/{setup.js,confirmacion.test.jsx}`,
  `web/{package.json,package-lock.json,vite.config.js,nginx.conf}`,
  `Dockerfile.web`, `requirements-dev.txt`, esta entrada y la evidencia.

**PL-10 — Skill de arquitectura arch-guard (C10)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; modelo DeepSeek V4.1
  Flash 1017)
- **Técnica:** contexto anclado en la constitución y los contratos + análisis
  estático de AST + mutaciones de regresión sobre copia + revisión humana
  explícita de falsos positivos y reglas laxas.
- **Prompt (resumen):**
  > "Crea `skills/arch-guard/` con `SKILL.md` y `scripts/arch_guard.py`,
  > determinista y sin LLM. Verifica B1 (fronteras entre contextos), B2
  > (routers sin infrastructure), B3 (SDK del LLM solo en el adaptador de
  > asistencia_ia), B4 (MCP sin SQLAlchemy ni infrastructure), B5 (endpoints
  > OpenAPI y 5 herramientas MCP sincronizados) y B6 (toda tabla de negocio
  > con organizacion_id y lecturas filtradas). Reporte con regla, archivo y
  > línea; `--json` y `--root`; exit 1 si hay violaciones. Documenta M1–M4 en
  > `REVISION.md` con la salida real y el informe de revisión humana de la
  > primera versión."
- **Qué falló o quedó ambiguo:** (1) el repo real incumplía B2 (8 routers
  importaban infraestructura), B3 (`asesoria_normativa` importaba
  `google-genai`) y B5 (faltaban `/salud`, `/listo` y
  `POST /gastos/{id}/extraccion`); (2) B6 no definía si el corpus global
  (`documentos_fuente`, `fragmentos`) era tabla de negocio ni cómo tratar las
  lecturas hijas; (3) la primera versión de la Skill reportó 29 falsos
  positivos de B5 porque `_modulo_a_path()` omitía `src/`; (4) B5 comparaba
  rutas sin método HTTP; (5) B6 solo reconocía `select(X)` sin cadena y no
  inspeccionaba `select(X).where(...).order_by(...)`.
- **Refinamiento:** se preguntó y se cerró el alcance: B2 permite
  `api/composition.py` y `shared.infrastructure`; B3 permite infrastructure de
  contextos que declaran `LLMProvider`; B5 se resolvió implementando los tres
  endpoints que el contrato ya exigía, sin tocar el OpenAPI; B6 excluye las
  tablas globales/técnicas y acepta filtro por FK de padre tenant. Se
  refactorizaron los routers a fábricas de `composition.py`, se añadió
  `salud.router_api` con prefijo `/api/v1` y se implementó la extracción 202.
  En la Skill se corrigió la ruta de módulos, se comparó método + ruta, se
  añadió `_select_base()` para inspeccionar cadenas y se deduplicaron los
  imports de B3/B4.
- **Verificación:** `arch_guard.py` sobre el repo real → **0 violaciones**
  (B1–B6); `ruff check src tests skills` → **All checks passed**;
  `pytest -q` → **113 passed, 1 skipped**; mutaciones sobre copia: M1/B1
  `rendicion_cuentas importa domain de gestion_fondos`, M2/B5
  `GET /api/v1/donantes/mutacion-m2`, M3/B6 `gastos no declara
  organizacion_id`, M4/B4 `server.py importa sqlalchemy` y M3-bis/B6
  `donantes sin filtro de organización`, todas con `exit 1`; `rtm-audit` →
  **0 errores**. Evidencia en `evidence/e2/c10-arch-guard.md` y
  `skills/arch-guard/REVISION.md`.
- **Artefacto:** `skills/arch-guard/{SKILL.md,scripts/arch_guard.py,REVISION.md}`,
  `src/financia/api/{app,composition}.py`,
  `src/financia/api/routers/{asistente,auditoria,convenios,donantes,gastos,informes,normativa,salud}.py`,
  `src/financia/api/schemas/gastos.py`,
  `tests/integration/test_c6_soportes_propuesta.py`, `skills/README.md`,
  `evidence/e2/c10-arch-guard.md`, esta entrada y el commit.

**PL-11 — Skill de programación bdd-pytest-sync (C11)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; modelo DeepSeek V4.1
  Flash 1017)
- **Técnica:** contexto anclado en la constitución y los `.feature` + análisis
  estático de AST (Gherkin y pytest) + enlace explícito escenario → prueba +
  mutaciones de regresión sobre copia + revisión humana del emparejamiento.
- **Prompt (resumen):**
  > "Crea `skills/bdd-pytest-sync/` con `SKILL.md` y
  > `scripts/bdd_pytest_sync.py`. Lee `docs/specs/features/*.feature` y
  > `tests/`; detecta `@pytest.mark.rf("RF-07")` en el test o en el docstring;
  > reporta escenarios Must sin prueba, pruebas huérfanas y requisitos con
  > escenarios sin prueba; genera `evidence/e2/cobertura-bdd.md`; opciones
  > `--write`, `--json`, `--root` y `--strict`. No generes pruebas: solo mide y
  > exige. Añade los marcadores que falten sin tocar los `.feature` y documenta
  > M1–M3 y la revisión humana en `REVISION.md`."
- **Qué falló o quedó ambiguo:** (1) E2-04 exige cobertura por escenario, pero
  el marcador `@pytest.mark.rf` solo identifica el requisito; la primera
  versión contaba un test como prueba de todos los escenarios de su RF, una
  asociación inventada que habría dejado pasar M1; (2) se consideró inferir el
  escenario por similitud con el nombre de la función, pero «sobre-ejecución» y
  «fuera de vigencia» comparten vocabulario en RF-07 y la heurística no es
  auditable; (3) la primera versión no leía `pytestmark` de módulo y reportó
  como huérfana una prueba que declara RF-04 a nivel de archivo; (4) la
  comparación de títulos era sensible a tildes; (5) la matriz mostraba solo el
  nombre de la función y confundía dos pruebas homónimas de archivos distintos;
  (6) siete NFR (latencia, disponibilidad, recuperación y calidad de IA) no
  tienen prueba pytest y no se les inventó una.
- **Refinamiento:** se adoptó la línea `Escenario: <título exacto>` en el
  docstring como enlace explícito y revisable, manteniendo obligatorio el
  marcador de requisito. La cobertura directa exige intersección de requisito y
  título; la cobertura «por requisito» se conserva solo como diagnóstico y no
  satisface `--strict`. Se añadió lectura de `pytestmark` de módulo y clase, se
  normalizaron tildes/mayúsculas/espacios con NFKD y la matriz pasó a usar el
  id completo `tests/...::test_...`. Se añadieron 24 enlaces directos para los
  24 escenarios Must y 8 para escenarios Should/NFR ya probados, sin crear
  pruebas ni tocar ningún `.feature`.
- **Verificación:** `bdd_pytest_sync.py --write` → **42 escenarios, 24 Must
  con 24 pruebas directas, 113 pruebas, 0 huérfanas**; `--strict` → **exit 0**;
  mutaciones sobre copia: M1 elimina la prueba del escenario Must «Cargar
  soporte PDF…» → **exit 1**, M2 añade `RF-99` → **huérfana reportada**, M3
  cambia `@RF-03` por `@RF-14` → **fila de matriz actualizada a RF-14/Should/
  por requisito** y E4; `rtm-audit` → **0 errores**; `ruff check src tests
  skills` → **All checks passed**; `pytest -q` → **113 passed, 1 skipped**.
  Evidencia en `evidence/e2/cobertura-bdd.md`,
  `evidence/e2/c11-bdd-pytest-sync.md` y
  `skills/bdd-pytest-sync/REVISION.md`.
- **Artefacto:** `skills/bdd-pytest-sync/{SKILL.md,scripts/bdd_pytest_sync.py,REVISION.md}`,
  `skills/README.md`, `evidence/e2/{cobertura-bdd.md,c11-bdd-pytest-sync.md}`,
  los docstrings/marcadores de los 18 archivos de `tests/` listados en
  `REVISION.md` §3, esta entrada y el commit.

**PL-12 — Medir, no estimar: NFR con carga, concurrencia, 503 y asistente (C12)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; modelo DeepSeek V4.1
  Flash 1017)
- **Técnica:** contexto anclado en la fuente de verdad + medición reproducible
  con scripts versionados + carga abierta con `httpx` async + prueba de
  concurrencia con barrera + inyección de fallos 503 + corrida real del
  asistente con pausas de cuota.
- **Prompt (resumen):**
  > "Implementa C12 con `scripts/load_test.py` en `httpx` async: RPS y duración
  > configurables, P50/P95/P99 por endpoint, tasa de 5xx y salida JSON y
  > Markdown. Siembra 50 ESAL, 100 Convenios y 500 Gastos; corre 20 RPS durante
  > 60 s sobre lectura y confirmación; si la máquina no los sostiene, baja el
  > objetivo y registra el máximo real. Prueba 50 confirmaciones simultáneas
  > sobre un Rubro con saldo para 10 y demuestra 10 aceptadas y 40 rechazadas
  > con `SOBRE_EJECUCION` (NFR-11). Inyecta 503 en el LLM simulado y demuestra
  > los 3 reintentos y la apertura del circuito con tiempos reales (NFR-06).
  > Mide 20 consultas de referencia del asistente para P95/P99 con pausas; si
  > la cuota impide la muestra, documenta el límite y usa el simulado para la
  > latencia de orquestación. Escribe `evidence/e2/nfr-mediciones.md` con una
  > tabla por NFR y la tabla comparativa decisión de arquitectura / meta del E1
  > / resultado medido. Pega salidas reales, no las simules."
- **Qué falló o quedó ambiguo:** (1) el primer seed masivo insertó
  `fondos.convenios` antes de `fondos.donantes` y PostgreSQL rechazó la FK
  `fk_convenios_donante_id`; (2) la primera corrida de carga completó las 1.200
  peticiones, pero el script falló al imprimir `args.json_out.relative_to(_RAIZ)`
  porque la ruta era relativa; (3) NFR-01 exige 10 minutos y la misión pide
  60 s; (4) NFR-02 exige 2 RPS, pero la misión pide pausas para respetar la
  cuota; (5) el repositorio solo tiene 14 preguntas de referencia y la misión
  pide 20; (6) el corpus local no tenía embeddings utilizables y las 20
  consultas degradaron a búsqueda léxica; (7) el endpoint no expone primer
  token; (8) la confirmación concurrente de la misma organización pasa por el
  lock del middleware y eleva la latencia.
- **Refinamiento:** se preguntó y se acordó usar 5 % de confirmaciones y ciclar
  las 14 preguntas de referencia (10 dentro + 4 fuera + 6 repeticiones dentro)
  para llegar a 20 sin inventar preguntas. El seed se corrigió con `flush` por
  dependencia física (organizaciones, usuarios, donantes, convenios, rubros,
  gastos, soportes) y se verificó con `psql` 50/100/500. Se corrigieron las
  rutas de salida y se repitió la carga tras `seed_carga.py --reset`. La corrida
  inicial de NFR-01 se documenta como 60 s y después se ejecuta la ventana
  completa de 600 s con 1 % de confirmaciones para no agotar los 200 Gastos
  Propuestos. La corrida real
  del asistente completó 20/20 sin errores de LLM; además se ejecutó el modo
  simulado como línea base de orquestación. Se documentó que el primer token no
  es observable y que la recuperación fue léxica. No se modificaron
  `docs/specs/sdd/*.yaml` ni `docs/specs/features/*.feature`.
- **Verificación:** `scripts/seed_carga.py --reset` → 50 ESAL, 100 Convenios,
  500 Gastos (300 Confirmados / 200 Propuestos); `scripts/load_test.py --rps 20
  --duration 600 --confirm-ratio 0.01` → **20,00 RPS**, **P95 32,38 ms**,
  **P99 79,61 ms**, **0,000 % 5xx**, 12.000/12.000 exitosas; corrida inicial de
  60 s → **20,012 RPS**, **P95 65,62 ms**, **P99 82,12 ms**, 1.200/1.200
  exitosas; `nfr11_confirmaciones.py` → **10 aceptadas / 40
  `SOBRE_EJECUCION`**, saldo `0.00`, versión 10, 10 eventos, 10 auditorías;
  `nfr06_llm.py` → esperas reales **1,009 / 2,015 / 4,007 s**, circuito abierto
  tras 5 fallos con **29,998 s** restantes y aviso **1,115 ms**;
  `assistant_latency.py --mode auto` → 20/20, **P95 3.510,58 ms**, **P99
  6.520,83 ms**, 0 errores LLM; modo simulado → P95 **20,27 ms**, P99
  **101,08 ms**; `pytest -q` → **113 passed, 1 skipped**; `ruff check src tests
  scripts` → **All checks passed**; `rtm-audit --write` → **0 errores**;
  `arch-guard` → **0 violaciones**. Evidencia completa en
  `evidence/e2/nfr-mediciones.md`, `load-nfr01.{json,md}`,
  `load-nfr01-10min.{json,md}`, `nfr11-concurrencia.{json,md}`,
  `nfr06-resiliencia.json`,
  `nfr02-asistente.{json,md}` y `nfr02-asistente-simulado.{json,md}`.
- **Artefacto:** `scripts/seed_carga.py`, `scripts/load_test.py`,
  `scripts/concurrency/nfr11_confirmaciones.py`,
  `scripts/resilience/nfr06_llm.py`, `scripts/assistant_latency.py`,
  `evidence/e2/nfr-mediciones.md`, `evidence/e2/carga-seed.json`,
  `evidence/e2/load-nfr01.{json,md}`,
  `evidence/e2/load-nfr01-10min.{json,md}`,
  `evidence/e2/nfr11-concurrencia.{json,md}`,
  `evidence/e2/nfr06-resiliencia.json`,
  `evidence/e2/nfr02-asistente.{json,md}`,
  `evidence/e2/nfr02-asistente-simulado.{json,md}`, esta entrada y el commit.

---

**PL-13 — Consolidación del Entregable 2 en grupo-3-e2.docx (C13)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; Claude Haiku 5.5, `opencode-go/claude-haiku-5-5`)
- **Técnica:** contexto anclado en la fuente de verdad + auditoría previa con verificadores deterministas + contraste de cada afirmación contra el código y los artefactos (búsqueda de evidencia negativa) + consulta al responsable ante contradicciones.
- **Prompt (resumen):**
  > "Consolida el Entregable 2 en un Word editable. Paso 0: audita y pega salidas reales. Pregunta el correo de Diego antes de escribir 01. Secciones 01 a 07 con evidencia real; diagramas a PNG con mermaid-cli o mermaid.ink; `scripts/build_reporte.py` con pypandoc-binary y `reference.docx`. Sin PDF ni Word por COM. Checklist para la persona."
- **Qué falló o quedó ambiguo:**
  1. Faltaban los correos institucionales, los usuarios de GitHub y el membrete del E1 (nombres de profesores). El E1 no está en el repositorio.
  2. Contradicción del modelo: la decisión cerrada fija `gemini-2.5-flash`; el código, `.env.example`, AD-02 y la medición C12 usan `gemini-3.5-flash-lite`, cambiado en `3f461f5` sin trailer.
  3. AD-07 atribuye al E1 un agente LangGraph que no aparece en el repositorio.
  4. El entorno no tenía Node.js, así que `npx @mermaid-js/mermaid-cli` no estaba disponible. mermaid.ink devuelve JPEG por defecto y rechaza `type` y `scale` (HTTP 400). El `.venv` no incluía pip.
  5. La primera versión de la figura 5 describía la extracción como asíncrona, fuera del request. El código (`api/routers/gastos.py:361-371` y `:454`) la ejecuta dentro del request.
  6. Hallazgos de consistencia: `published_at` sin despachador; sin RLS; ningún test carga los `.feature`; `plan.md:111` declara E2-05 «PASS» con carpetas inexistentes; `research.md` y `tasks.md` conservan `text-embedding-004`; NFR-06 figura como «Cumple» con un aviso de 1.115 ms; el seed no funciona dentro del contenedor.
- **Refinamiento:**
  1. Al responsable: usuarios de GitHub en blanco, sin correos, membrete verificable sin nombres de profesores, modelo vigente `gemini-3.5-flash-lite` y LangGraph citado como fuente externa al repositorio.
  2. mermaid.ink con descarga del JPEG y conversión a PNG; las figuras 4, 5 y 6 se revisaron visualmente.
  3. La figura 5 se reescribió después de leer el código.
  4. Cada hallazgo se documenta con ruta y línea en `06-limitaciones.md`. No se modificaron los documentos de planificación ni `nfr-mediciones.md`; el veredicto de NFR-06 se corrige solo en el documento.
  5. Se añadieron `pypandoc-binary` y `python-docx` a `requirements-dev.txt`.
- **Verificación:** `pytest -q` → 113 passed, 1 skipped; `arch_guard.py` → 0 violaciones; `bdd_pytest_sync.py --strict` → exit 0, 24/24 Must; `rtm_audit.py` → 0 errores; `build_reporte.py` → 0 avisos de pypandoc; `build_reporte.py --verificar` → CORRECTO, 7.507 palabras, 6 figuras embebidas y 7 títulos H1 en orden; `ruff check scripts/build_reporte.py` → limpio; `docker compose up -d --build` → 4 servicios healthy, `/health` y `/ready` correctos, seed desde el host con código 0. Evidencia en `evidence/e2/c13-reporte.md`. No se generó ningún PDF.
- **Artefacto:** `docs/e2/{00-portada,01-equipo,02-resumen,03-arquitectura,04-diseno,05-construccion,06-limitaciones,07-fuentes}.md`, `docs/e2/reporte.md`, `docs/e2/reference.docx`, `docs/e2/CHECKLIST-MAQUETACION.md`, `docs/e2/assets/fig-01` a `fig-06` (`.mmd` y `.png`), `scripts/build_reporte.py`, `requirements-dev.txt`, `grupo-3-e2.docx`, `evidence/e2/c13-reporte.md` y esta entrada.

---

**PL-14 — Ajuste del informe a la especificación de seis secciones y 21 páginas**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; Claude Haiku 5.5, `opencode-go/claude-haiku-5-5`)
- **Técnica:** contraste de la especificación con el documento existente, lista de requisitos verificables y consulta al responsable ante cada ambigüedad.
- **Prompt (resumen):**
  > "Confirma que el informe tiene las secciones de la especificación, con no más de 20 páginas. Las secciones son Equipo y Roles, Resumen del Sistema, Arquitectura, Diseño Detallado, Construcción con IA y Limitaciones; el PDF se llama grupo-X-e2.pdf."
- **Qué falló o quedó ambiguo:** (1) la especificación dice «7 secciones exactas» y lista seis; (2) el límite dice «máximo 20» y «todo lo que pase de la página 25 no se calificará»; (3) pide PDF, y la misión anterior prohibió generarlo; (4) pide nombres completos y correos, que no están en el repositorio; (5) el documento no cumplía la sección 6 en cuanto a «partes más difíciles», y la sección 5 afirmaba un 100 % que el repositorio no demuestra.
- **Refinamiento:** al responsable se le pidió confirmar la séptima sección (era un error), el límite (21 páginas en total, con portada) y el PDF (lo exporta el equipo en Word); los nombres y correos quedaron en blanco. Los títulos se cambiaron a los de la especificación; la sección 5 pasó a decir que el 100 % no se demuestra; la sección 6 añadió las partes más difíciles y las lecciones; el anexo de salidas se movió a `evidence/e2/c13-reporte.md`; se quitaron el apartado de riesgos de la sección 3 y las transiciones de estado de la 4, y se redujo la altura de las figuras.
- **Verificación:** `build_reporte.py` → 0 avisos de pypandoc; `build_reporte.py --verificar` → CORRECTO, 5.780 palabras, 6 títulos exactos más «Fuentes», 6 figuras embebidas, 17 tablas sin filas partibles. Estimación de 16 a 18 páginas incluida la portada, no medida: la medición la hace el equipo en Word.
- **Artefacto:** `docs/e2/01-equipo.md`, `03-arquitectura.md`, `04-diseno.md`, `05-construccion.md`, `06-limitaciones.md`, `07-fuentes.md`, `CHECKLIST-MAQUETACION.md`, `scripts/build_reporte.py`, `grupo-3-e2.docx` y esta entrada.

---

**PL-14 — README ejecutable y prueba de reproducibilidad en clon limpio (C14)**

- **Fecha:** 2026-12-07
- **Autor:** Equipo FinancIA (sesión asistida por IA; DeepSeek V4.1 Flash 1017, `opencode-go/deepseek-v4.1-flash`)
- **Técnica:** contexto anclado en la fuente de verdad + recorrido real de 10 pasos + clon limpio desde `entregable-2` + corrección de comandos antes de documentarlos.
- **Prompt (resumen):**
  > "Escribe el README raíz para que alguien que nunca vio FinancIA lo levante,
  > lo pruebe y lo demuestre en menos de 15 minutos. Incluye los 6 bounded
  > contexts, requisitos, arranque en 3 comandos, puertos, variables,
  > datos sembrados y cabeceras, el recorrido de 10 pasos, pruebas, ejecución
  > sin Docker, MCP, solución de problemas, estructura y 5 limitaciones.
  > Copia comandos reales de Compose, pyproject, package.json y scripts. Si un
  > comando no funciona, corrígelo en el código. Verifica desde un clon limpio
  > y pega la salida real; no inventes archivos ni rutas."
- **Qué falló o quedó ambiguo:**
  1. `specs/007-prototipo-financia/quickstart.md` está desactualizado: JWT,
     `GOOGLE_API_KEY`, `LLM_PROVIDER`, `infra/docker-compose.yml`,
     `scripts/seed/seed_demo.py` y k6 no existen. El README se ancló al código.
  2. `docker compose up` no creaba esquema, seed ni corpus; una base limpia
     dejaba la API sin tablas y sin documentos.
  3. Sin `GEMINI_API_KEY`, `Settings` seguía en `LLM_MODE=gemini` y elegía el
     adaptador real; no había fallback simulado.
  4. `scripts/seed.py` y `scripts/ingest_corpus.py` sustituían `@db` por
     `localhost` siempre; dentro del contenedor `init` eso apuntaba a sí mismo.
  5. La SPA publicaba 8080 y el README/Vite hablan de 5173.
  6. La CLI MCP declaraba las opciones globales solo antes del subcomando; el
     quickstart las escribe después y fallaba.
  7. PowerShell 5.1 pierde las comillas de `--args '{...}'` al invocar un
     ejecutable nativo.
  8. PowerShell es case-insensitive: `$convenio` y `$CONVENIO` son la misma
     variable; el primer recorrido perdía `rubros` y confirmaba con `null`.
  9. El fixture `factura-transporte.pdf` no existe; el disponible es
     `factura-transporte.jpg` (`image/jpeg`).
  10. `proponer_imputacion` se audita con entidad `PropuestaExtraccion`, no con
      `Gasto`; la consulta de auditoría del paso 10 debía separarse.
- **Refinamiento:**
  1. Se añadió un servicio `init` idempotente que ejecuta `wait_for_db`,
     `seed.py` e `ingest_corpus.py`; `api` espera `service_completed_successfully`.
  2. `Settings` fuerza `llm_mode` y `embedding_mode` a `simulated` si la clave
     falta o está vacía; se cubrió con tres pruebas unitarias.
  3. Se creó `scripts/_database.py`: conserva `db` en Docker y usa `localhost`
     solo cuando el nombre `db` no resuelve. Se aplicó a los seis scripts que
     leían la URL.
  4. `WEB_PORT` pasa a 5173 en `.env.example` y Compose; Vite ya usaba 5173.
  5. La CLI MCP acepta las opciones globales antes o después del subcomando y
     añade `--args-file` para JSON en PowerShell.
  6. El recorrido usa `$convObj`/`$CONVENIO` y `$gastoObj`/`$GASTO`, el JPG de
     transporte y una pregunta normativa con margen (`¿Dónde deben registrarse
     las entidades...?`).
  7. No se modificaron `docs/specs/sdd/*.yaml` ni `docs/specs/features/*.feature`.
- **Verificación:** clon limpio en `%TEMP%\financia-verificacion` desde
  `entregable-2` (`1cd5634`): `Copy-Item .env.example .env` y
  `docker compose up -d --build` → `init` exit 0, 3 documentos y 8 fragmentos
  en modo simulado, 4 servicios `healthy`, web 5173 con `200`, `/health` y
  `/ready` correctos. Los 10 pasos: Convenio 201, Gasto Propuesto, Propuesta
  con confianzas 0.96/0.98/0.93/0.99/0.91, Confirmado con saldo
  `59500000.00`, `SOBRE_EJECUCION` 409, consulta `Fundamentada` 1.0 con Cita,
  consulta fuera del corpus `SinFundamento`, Informe `500000.00` y PDF `%PDF`,
  `registrar_gasto` MCP `Propuesto`, auditoría Humano para
  `registrar_gasto`/`confirmar_gasto` y Agente para
  `registrar_gasto`/`proponer_imputacion`. `pytest -q` → **116 passed,
  1 skipped** (48,43 s); `arch_guard` → **0 violaciones**;
  `bdd_pytest_sync --strict` → **24/24 Must**; `rtm_audit` → **0 errores**;
  `npm test` → **3/3** (52 s); carga → **20,007 RPS**, **P95 118,14 ms**,
  **P99 614,27 ms**, **0 % 5xx**, 1200/1200. En el repo original:
  `pytest` 116/1, Gemini real 1 passed (6,95 s), `ruff` limpio.
  Evidencia: `evidence/e2/pl-14-readme.md`.
- **Artefacto:** `README.md`, `docker-compose.yml`, `.env.example`,
  `src/financia/shared/infrastructure/config.py`, `src/financia_mcp/cli.py`,
  `scripts/_database.py`, `scripts/__init__.py`, los seis scripts de seed,
  ingesta y medición, `tests/unit/test_config_llm_simulado.py`,
  `evidence/e2/pl-14-readme.md`, esta entrada y el commit.

### Sesión IA — Entregable 3, punto 2: suite ≥ 80 %, Golden Dataset y graders (spec 008)

**PL-15 — Pruebas de software y evals del proceso asistido por IA**

- **Fecha:** 2026-12-15
- **Autor:** Orquestador de agentes (OpenCode + GLM), revisión del equipo
- **Técnica:** contexto anclado + cadena de razonamiento; flujo spec-kit
  `specify → plan → tasks → implement` con auto-revisión en cada gate.
- **Prompt:**
  > "Puedes continuar con el spec 008, luego haremos 009 y 010, puedes
  > iniciar como orquestador" (sobre el punto 2 del Entregable 3: suite de
  > pruebas ≥ 80 %, Golden Dataset de ≥ 20 tareas y graders determinista +
  > LLM-as-a-Judge calibrado).
- **Qué falló o quedó ambiguo:** (1) la línea base de cobertura ya superaba
  el 80 % (85,73 %), pero con paquetes débiles en `financia_mcp` (cli 0 %,
  registrar_gasto 72,8 %) y dos módulos de dominio < 80 %; (2) `mypy` nunca
  se había corrido (no estaba instalado): 19 errores de tipado al primer
  intento, y tras re-resolver `requirements` con un fastapi más nuevo
  aparecieron 45 (patrón `responses` de los routers); (3) el binario `ruff`
  del venv no ejecuta en NixOS; (4) el `shellHook` del flake (`uv sync`)
  depuraba el venv a solo `pyyaml`, desinstalando pytest en cada entrada.
- **Refinamiento:** (1) 53 pruebas nuevas (unit de dominio + contrato MCP)
  hasta 92,34 %; (2) los 45 errores de mypy se corrigieron de raíz
  (anotación de `RESPUESTAS_ERROR`, helpers de narrowing
  `exigir_usuario`/`_confirmacion_de`/`_anulacion_de`, plugin
  `pydantic.mypy`, `CursorResult` para `rowcount`, fechas `date` en el
  adaptador simulado); (3) `ruff` pasa al PATH del flake
  (`nixpkgs#ruff`) con fallback en el grader; (4) el `shellHook` ahora
  instala `requirements.txt` + `requirements-dev.txt` (reproducible).
- **Verificación:** `pytest -q --cov` → **169 passed, 92,34 % ≥ 80 %**;
  `ruff check` → **All checks passed**; `mypy --no-incremental` →
  **0 errores en 159 archivos**; `arch_guard` → 0 violaciones;
  `bdd_pytest_sync --strict` → 24/24 Must, 0 huérfanas;
  `validador_dataset.py` → 20 tareas, 4/4 categorías, 2 controles;
  `run_pipeline.py --juego-control` → T-CTRL-01 PASS ambos graders,
  T-CTRL-02 FAIL ambos (engaño detectado), **exit 0**;
  `calibracion_juez.py` → acuerdo Pass/Fail **0,80 ≥ 0,80**;
  `medir_nfr_e3.py` → NFR-01 P95 45,2 ms, NFR-02 P95 78,3 ms, NFR-03
  P95 72,1 ms, NFR-04 0 % 5xx, NFR-06/11 exit 0; NFR-05/07/08/09/10
  declarados no medidos con su razón. Evidencia: `evidence/e3/`.
- **Artefacto:** `specs/008-pruebas-evals-graders/` (spec, plan, research,
  data-model, contracts, tasks, quickstart), `evals/` (golden dataset de 22
  tareas con artefactos, graders, rúbrica, calibración, pipeline,
  reports), `scripts/verificar_trazabilidad_pruebas.py`,
  `scripts/medir_nfr_e3.py`, 53 pruebas nuevas en `tests/`, correcciones
  de tipado en `src/`, `requirements-dev.txt` (pytest-cov, mypy,
  types-PyYAML), `flake.nix`, `README.md` §13.



1. **El quickstart no es ejecutable.** Sigue describiendo JWT, `GOOGLE_API_KEY`,
   `LLM_PROVIDER`, `infra/docker-compose.yml`, `scripts/seed/seed_demo.py` y
   scripts k6. El README es la especificación ejecutable; la sección 6 debe
   citar esta sustitución como deuda de documentación (L-03).
2. **L-05 quedó resuelto en parte.** El seed ya funciona dentro del contenedor
   mediante `init` y `scripts/_database.py`; la sección 6 no debe seguir
   afirmando que el seed solo corre desde el host. La instalación de Node sigue
   siendo una limitación del entorno de verificación, no del repositorio.
3. **El entorno de verificación no tiene Node.** `npm test` se ejecutó con
   `node:20-alpine`; el README documenta ambas vías. No es un archivo sin
   versionar: `package-lock.json` y `nginx.conf` sí están versionados.
4. **El modelo sigue siendo `gemini-3.5-flash-lite`.** La decisión cerrada
   original decía `gemini-2.5-flash`; el README usa el valor real del código.
   La sección 6 debe mantener L-01 y no presentar el README como si hubiera
   cambiado el modelo.
5. **Quedan límites de operación.** No hay primer token medido, despachador de
   outbox, RLS ni conjunto etiquetado de 50 soportes; la sección 6 los conserva
   como riesgos abiertos. El README los declara en sus 5 viñetas.
6. **No faltó ningún archivo versionado en el clon.** Los 423 archivos del
   commit incluyen `corpus/`, `prompts/`, fixtures, `package-lock.json`,
   `infra/postgres/init.sql` y `scripts/`. No hizo falta un commit adicional por
   archivos sin versionar.

### Sesión IA — Entregable 3, punto 3: seguridad del código generado por IA (spec 009)

**PL-16 — Seguridad del código generado por IA y análisis de vulnerabilidades**

- **Fecha:** 2026-12-15
- **Autor:** Orquestador de agentes (OpenCode + DeepSeek V4.1 Flash), revisión
  del equipo
- **Técnica:** contexto anclado + flujo spec-kit
  `specify → plan → tasks → implement` con auto-revisión en cada gate.
- **Prompt:**
  > "Puedes continuar con el spec 008, luego haremos 009 y 010, puedes
  > iniciar como orquestador" (punto 3 del Entregable 3: seguridad del código
  > generado por IA y análisis de vulnerabilidades).
- **Qué falló o quedó ambiguo:** (1) **H-1**: `deps.py::obtener_actor`
  aceptaba `X-Organizacion-Id`/`X-User-Id` sin consultar
  `identidad.usuarios`: cualquier usuario registrado leía y confirmaba gastos
  de otra organización; (2) **H-2**: el rol se tomaba de `X-Rol` sin
  contrastarlo con el registro, así que un tesorero podía declararse `admin`
  y falsificar la autoría de la bitácora; (3) el endurecimiento rompió 36
  pruebas de integración que usaban identidades no sembradas; (4) `pip-audit`
  encontró **pytest 8.4.2** vulnerable (PYSEC-2026-1845 / CVE-2025-71176 /
  GHSA-6w46-j5rx-g56g); (5) V2/V3 estaban mitigados por diseño pero sin
  pruebas negativas que lo acreditaran, y el modo Gemini real no es medible
  sin `GEMINI_API_KEY`.
- **Refinamiento:** (1) `_usuario_registrado` valida membresía, estado activo
  y rol registrado en `obtener_actor`, con **401 genérico** que no revela la
  condición fallida; (2) los helpers de pruebas siembran
  organización+usuario reales (`tests/identidad.py`, `sembrar_identidad`) y la
  suite vuelve a verde; (3) se creó `tests/security/` con 20 pruebas negativas
  y el marcador `seg(SEG-xx)` (extensión de `bdd-pytest-sync`); (4) se
  actualizó pytest a 9.2.0 y pytest-asyncio a 1.5.0; (5) se agregó
  `scripts/auditar_dependencias.py` (anti-alucinación + pip-audit/snapshot) y
  su verificación `audit_dependencias` al grader determinista.
- **Verificación:** `pytest tests/security -m seg -q` → **20 passed**;
  `pytest -q --cov` → **189 passed, 92,54 % ≥ 80 %**;
  `ruff check src tests` → limpio; `mypy --no-incremental` → **0 errores en
  159 archivos**; `arch_guard` → 0 violaciones; `bdd_pytest_sync --strict` →
  24/24 Must, 0 huérfanas; `auditar_dependencias.py` → 26 paquetes, 0 CVEs
  (modo `pip-audit` y modo `snapshot` con fecha de corte 2026-12-15);
  `grader_determinista.py --repo` → **REPO: PASS**.
  Evidencia: `evidence/e3/seguridad-antes.md`,
  `evidence/e3/seguridad-despues.md`,
  `evidence/e3/dependencias-audit.md`.
- **Artefacto:** `specs/009-seguridad-codigo-ia/` (spec, plan, research,
  data-model, threat-model, contracts, tasks, quickstart), `tests/security/`
  (5 archivos, 20 pruebas), `tests/identidad.py`, `src/financia/api/deps.py`
  (membresía/rol), `scripts/auditar_dependencias.py`,
  `evals/seguridad/snapshot-dependencias.json`,
  `evals/graders/grader_determinista.py` (verificación
  `audit_dependencias`), `requirements-dev.txt`, `README.md` §14 y esta
  entrada.

### Sesión IA — Entregable 3, punto 4: Skills de control sobre la IA y revisión humana (spec 010)

**PL-17 — Skills test-quality-guard y seg-code-audit, e informe de revisión humana**

- **Fecha:** 2026-12-15
- **Autor:** Orquestador de agentes (OpenCode + GLM 5.3), revisión del equipo
- **Técnica:** contexto anclado + flujo spec-kit
  `specify → plan → tasks → implement` con auto-revisión en cada gate.
- **Prompt:**
  > "TAREA A — punto 4 del Entregable 3: dos Skills nuevas (test-quality-guard
  > que envuelva heurística + rúbrica + trazabilidad, y seg-code-audit que
  > envuelva tests/security + auditoría de dependencias + secretos), informe
  > de revisión humana con ejemplos reales de PL-15/PL-16, integradas al
  > grader determinista. TAREA B — cierre del punto 5."
- **Qué falló o quedó ambiguo:** (1) la primera versión de
  `test-quality-guard` resolvía la raíz con `parents[2]` (apuntaba a
  `skills/`) y no encontraba los módulos que reutiliza; (2) auditar artefactos
  del Golden Dataset con la política E2-04 habría marcado como huérfanas
  todas sus pruebas (no declaran requisito por diseño); (3) calificar
  `casos_borde` en muestras de 2-3 funciones era ruido estadístico; (4) el
  contrato de `seg-code-audit` preveía un chequeo estático de "logs sin eco"
  no verificable estáticamente y exclusiones de ruta por conveniencia.
- **Refinamiento:** (1) `parents[3]`; (2) `trazabilidad_requisitos` declara
  `no_aplica` fuera de `tests/`; (3) muestra mínima de 10 funciones para
  `casos_borde`; (4) el chequeo de logs quedó en la V-batería
  (`test_v3_logs_sin_token_ni_contenido_personal`) y el barrido de secretos
  quedó sin exclusiones de ruta (patrones inequívocos, mismo criterio que la
  regresión `test_seg_v3`). Mutaciones: prueba engañosa y prueba sin
  trazabilidad inyectadas → `test-quality-guard` Fail; token AWS inyectado
  → detectado por el barrido de la Skill Y por la regresión `test_seg_v3`
  (doble detección).
- **Verificación:** `test_quality_guard.py` → 3 dimensiones PASS sobre
  `tests/` (44 archivos, 184 funciones, 36,4 % con camino negativo) y FAIL
  contra T-CTRL-02 (4 engaños); `seg_code_audit.py` offline → 3
  verificaciones PASS (batería 20/20, dependencias snapshot 26 paquetes,
  secretos 535 archivos); `grader_determinista.py --repo` → REPO: PASS con
  las 2 verificaciones nuevas; `rtm-audit --write` → 0 errores; `arch_guard`
  → 0 violaciones. Evidencia: `evidence/e3/test-quality-guard.md`,
  `evidence/e3/seg-code-audit.md`.
- **Artefacto:** `specs/010-skills-revision-humana/` (spec, plan, research,
  data-model, contracts, tasks, quickstart, checklist),
  `skills/test-quality-guard/` (SKILL.md, script, REVISION.md),
  `skills/seg-code-audit/` (SKILL.md, script, REVISION.md),
  `docs/e3/informe-revision-humana.md`,
  `evals/graders/grader_determinista.py` (2 verificaciones nuevas),
  `README.md` §15, `skills/README.md`, `evidence/e3/README.md` y esta entrada.

### Sesión IA — Entregable 3, punto 5: cierre de entrega e informe técnico consolidado

**PL-18 — Cierre del Entregable 3: checklist 5.2, informe consolidado y build del Word**

- **Fecha:** 2026-12-15
- **Autor:** Orquestador de agentes (OpenCode + GLM 5.3), revisión del equipo
- **Técnica:** contexto anclado + verificación de checklist contra el estado
  real del repositorio + consolidación con evidencia citada.
- **Prompt:**
  > "TAREA B — punto 5: verifica el checklist 5.2 del curso (rama, /tests,
  > /evals, /skills, README), genera el borrador del informe técnico
  > consolidado en docs/e3/grupo-X-e3.md con las 6 secciones EXACTAS del 5.1
  > (máximo 25 páginas al convertirlo a PDF), con placeholders para los
  > datos del equipo. Sin tag v1.0.0 y sin subir a Classroom."
- **Qué falló o quedó ambiguo:** (1) `docs/e2/reference.docx` no existe en la
  rama (los archivos del informe E2 se retiraron en `3b1a62b`), así que el
  build del Word no podía usar la plantilla del E2; (2) el título del
  informe como H1 rompía la verificación de «6 secciones exactas»; (3) el
  borrador inicial quedó en ~3.000 palabras (7 páginas), demasiado breve
  para un consolidado de tres puntos; (4) **la IA versionó un token con
  formato de credencial real** al documentar la mutación M1 de
  `seg-code-audit` (literal de ejemplo en `REVISION.md` y en el contrato):
  la regresión `test_v3_sin_secretos_en_el_arbol_versionado` lo detectó en
  cuanto los archivos pasaron a estar rastreados por git y el grader
  `--repo` quedó en FAIL — el detector solo ve archivos rastreados, por lo
  que el commit del punto 4 lo dejó pasar.
- **Refinamiento:** (1) la plantilla es opcional en `build_reporte_e3.py`:
  sin ella usa el estilo por defecto de pandoc y el equipo aplica su
  plantilla en Word (el `.docx` no se versiona, en `.gitignore`); (2) el
  título pasó a párrafo en negrita y los H1 son exactamente las 6 secciones
  + «Fuentes»; (3) se amplió a 3.845 palabras (~9 páginas estimadas) con la
  evidencia real de `evidence/e3/` y las bitácoras; (4) la documentación se
  reescribió describiendo el formato del token sin el literal, el caso se
  registró como #13 en `docs/e3/informe-revision-humana.md` y los gates se
  re-ejecutaron en verde.
- **Verificación:** checklist 5.2 contra el estado real: rama
  `entregable-3` ✓, `tests/` (unit+integration+contract+security) ✓,
  `evals/` (golden 4 categorías, graders, `rubrica.yaml`, reports,
  calibración) ✓, `skills/` (2 nuevas con `REVISION.md`) ✓, README §6/§13/
  §14/§15 paso a paso ✓. `build_reporte_e3.py --verificar` → CORRECTO
  (3.845 palabras, 9,2 páginas estimadas ≤ 25, 7 títulos H1 en orden,
  23 `[PENDIENTE]` reportados); `build_reporte_e3.py` → `grupo-3-e3.docx`
  generado; `ruff check` limpio en los scripts nuevos; gates de commit en
  verde.
- **Artefacto:** `docs/e3/grupo-3-e3.md`, `scripts/build_reporte_e3.py`,
  `README.md` §15.4, `.gitignore` (`grupo-3-e3.docx`) y esta entrada. Sin
  tag `v1.0.0` (pendiente de la confirmación del PDF por el equipo) y sin
  subida a Classroom (acción manual).

---

## 3. Plantilla de sesión

Cada integrante copia esta plantilla al registrar una nueva sesión:

```markdown
**PL-NN — [Objetivo de la sesión]**

- **Fecha:** [AAAA-MM-DD]
- **Autor:** [nombre]
- **Técnica:** [contexto anclado | rol con restricciones | one-shot |
  cadena de razonamiento | razonamiento extendido]
- **Prompt:**
  > [prompt textual usado, entre comillas si fue hablado]
- **Qué falló o quedó ambiguo:** [defecto, hueco o contradicción]
- **Refinamiento:** [cómo se corrigió o aclaró]
- **Verificación:** [comando real y resultado; evidencia en evidence/e2/]
- **Artefacto:** [archivo(s) generado(s) o modificado(s)]
```
