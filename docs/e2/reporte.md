::: {custom-style="Portada texto"}
**Universidad Nacional**

**Facultad de Ingeniería**

ISIA 2026-II
:::

::: {custom-style="Portada titulo"}
FinancIA: prototipo funcional
:::

::: {custom-style="Portada texto"}
Entregable 2, Grupo 3

Copiloto de trazabilidad de fondos para entidades sin ánimo de lucro

7 de diciembre de 2026
:::

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>Tabla de contenido</w:t></w:r></w:p>
<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \o "1-2" \h \z \u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Para actualizar esta tabla en Word, seleccione el campo y pulse F9.</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# 1. Equipo y Roles

El Grupo 3 de ISIA 2026-II desarrolló FinancIA en dos entregables. La tabla identifica a los cuatro integrantes y el rol técnico que lideró en el Entregable 2. Los campos de nombre completo, correo institucional y usuario de GitHub se completarán por el equipo antes de la entrega.

| Integrante | Nombre completo | Correo institucional | Usuario de GitHub | Rol técnico que lideró en el E2 |
| :--- | :--- | :--- | :--- | :--- |
| Sebastián | | | | Arquitectura, agente y servidor MCP |
| Jonathan | | | | Modelo de datos, dominio en código y arch-guard |
| Juan David | | | | API, contratos y bdd-pytest-sync |
| Diego | | | | IA, RAG, observabilidad, mediciones e informe |

## 1.1 Áreas de cada integrante

- **Sebastián** dirigió la arquitectura del monolito modular (AD-01), la frontera de contextos y el agente que solo propone. Sus artefactos principales son `src/financia_mcp/`, la máquina de estados `src/financia/contexts/asistencia_ia/application/flujo.py` (AD-07) y las decisiones de `docs/e2/DECISIONES.md`.
- **Jonathan** dirigió el modelo físico y el dominio. Sus artefactos son `specs/007-prototipo-financia/data-model.md`, los agregados de `src/financia/contexts/*/domain` y la Skill `skills/arch-guard`.
- **Juan David** dirigió la API y los contratos (E2-02). Sus artefactos son `specs/007-prototipo-financia/contracts/`, `src/financia/api/` y la Skill `skills/bdd-pytest-sync`.
- **Diego** dirigió la parte de IA: extracción con Gemini, RAG normativo, observabilidad, mediciones NFR y este informe. Sus artefactos son `src/financia/contexts/asistencia_ia/`, `src/financia/contexts/asesoria_normativa/`, `src/financia/shared/observability/`, `scripts/load_test.py` y `docs/e2/`.

## 1.2 Nota sobre la atribución en el historial

Los 14 commits del Entregable 2 (desde `6b3a0f7` hasta `841753d`) tienen como autor de git a `DiegoPhd`, incluidos los que tocan dominio y API. El historial no permite, por tanto, comprobar quién escribió cada parte. La asignación de roles de esta sección procede de la organización del grupo y no del historial de git. La bitácora `docs/specs/prompt-logbook-2.md` registra el trabajo por sesión, pero no por integrante.

# 2. Resumen del Sistema y Prototipo

## 2.1 Qué es FinancIA

1. Copiloto de trazabilidad de fondos para entidades sin ánimo de lucro (ESAL) colombianas.
2. Registra cada gasto contra el convenio y el rubro del donante que lo financia.
3. Bloquea la sobre-ejecución y los gastos fuera de vigencia o sobre el límite administrativo (INV-CON-02, INV-CON-03 e INV-CON-04).
4. La IA, detrás de un puerto `LLMProvider`, propone la extracción de un soporte y su imputación; solo una persona confirma el gasto (constitución, principio III).
5. Responde consultas normativas con citas verificables y declara «Sin fundamento» si ningún fragmento supera 0,75 (INV-NOR-01).
6. Genera el informe de ejecución por convenio en PDF y expone cinco herramientas MCP con los mismos permisos e invariantes que la API.

## 2.2 Qué funciona hoy

Cada punto tiene una comprobación repetible. Las cifras proceden de `evidence/e2/`.

- **Donantes y convenios.** NIT de 9 dígitos con dígito de verificación módulo 11, único por organización (RF-01); convenios con rubros y topes (RF-02). Prueba: `tests/unit/test_rf01_nit.py`.
- **Confirmación con bloqueo.** Rechazo con `SOBRE_EJECUCION`, `FUERA_DE_VIGENCIA` y `LIMITE_ADMINISTRATIVO` (RF-07, RF-15). Con 50 confirmaciones simultáneas sobre un rubro con saldo para 10: 10 aceptadas, 40 `SOBRE_EJECUCION` y saldo final 0,00 (NFR-11). Prueba: `tests/integration/test_c5_invariantes.py`; medición: `evidence/e2/nfr11-concurrencia.md`.
- **Soporte y propuesta.** Un soporte PDF, JPG o PNG de hasta 10 MB crea un gasto Propuesto y una propuesta con Confianza por campo (RF-03, RF-04). La propuesta real de Gemini se registró en PL-08 y PL-09 (`evidence/e2/pl-09-c9-salida-donante.md`).
- **Consulta normativa.** En la corrida de PL-07: 9 de 9 respuestas Fundamentadas con cita y 4 de 4 SinFundamento fuera del corpus (RF-08, RF-09). Ficheros: `evidence/e2/pl-07-consultas.json` y `evidence/e2/pl-07-fuera-corpus.json`.
- **Servidor MCP.** `tools/list` devuelve exactamente cinco herramientas. Si el agente pide `confirmar=true`, recibe 403 `SIN_PERMISO` y no llama a la API (RF-12). Prueba: `tests/contract/test_c8_mcp_tools.py`.
- **Informe para el donante.** PDF por convenio y fecha de corte, con hash y total igual a la suma de líneas (RF-11). Artefacto: `evidence/e2/c9-informe-donante.pdf`.
- **Bitácora.** Registro de solo anexado con usuario, actor, acción y propuesta del agente (RF-13). Prueba: `tests/unit/test_rf13_auditoria.py`.
- **Resiliencia del LLM.** Esperas reales de 1,009 s, 2,015 s y 4,007 s entre reintentos, y circuito abierto tras el quinto fallo (NFR-06). Evidencia: `evidence/e2/nfr06-resiliencia.json`.
- **Latencia de la API.** 20,00 RPS sostenidos durante 600 s, P95 32,38 ms, P99 79,61 ms y 0 % de errores 5xx (NFR-01). Evidencia: `evidence/e2/load-nfr01-10min.md`.
- **Interfaz.** Cuatro pantallas React con errores en formato Problem Details, según PL-09 (`npm test`: 3 pruebas en verde). Esta sesión no volvió a ejecutar `npm test` porque Node.js no está instalado en el equipo.

## 2.3 Cómo se levanta en tres comandos

Desde la raíz del repositorio, en PowerShell:

```powershell
Copy-Item .env.example .env                  # solo la primera vez; luego completar GEMINI_API_KEY o usar LLM_MODE=simulated
docker compose up -d --build                 # levanta db, api, mcp y web
.venv\Scripts\python.exe scripts\seed.py     # siembra la organización de demostración
```

Verificado en esta sesión con el `.env` ya existente: `docker compose up -d --build` terminó con código 0 y los cuatro servicios quedaron `healthy`; `GET /health` devolvió `{"estado":"ok"}`; `GET /ready` devolvió `{"estado":"listo","baseDatos":"ok","pgvector":"ok"}`; el seed se ejecutó con código 0 desde el host; la web respondió 200 en `http://localhost:8080`. El seed debe lanzarse desde el host porque `scripts/seed.py` reemplaza el host `db` por `localhost` (límite L-05 en `06-limitaciones.md`).

## 2.4 Rama y repositorio

El código del Entregable 2 está en la rama `entregable-2` del repositorio `ISIA-Grupo-3/Financ-IA`: <https://github.com/ISIA-Grupo-3/Financ-IA/tree/entregable-2>. El último commit anterior a la sesión C13 es `841753d`. Esta entrega no incluye ningún `push`.

# 3. Arquitectura del Sistema

## 3.1 Dominios del Entregable 1

FinancIA es un monolito modular con seis bounded contexts, definidos en `docs/specs/sdd/domain-model.yaml` (Entregable 1). Cada contexto tiene su código en `src/financia/contexts/<contexto>/{domain,application,infrastructure}` y su propio esquema de PostgreSQL. Las referencias entre contextos son por identificador, sin llave foránea, y la regla E2-03 prohíbe que un contexto importe `domain` o `application` de otro.

| Contexto (E1) | Tipo | Responsabilidad | Esquema | Agregados |
| :--- | :--- | :--- | :--- | :--- |
| GestionFondos | Core | Donantes, convenios, rubros, topes y saldo | `fondos` | Donante, Convenio |
| EjecucionGastos | Core | Gastos, soportes, confirmación y anulación | `ejecucion` | Gasto |
| AsistenciaIA | Supporting (anticorrupción frente al LLM) | Extracción y propuesta; nunca confirma | `asistencia` | PropuestaExtraccion |
| AsesoriaNormativa | Supporting | Corpus versionado, recuperación y citas | `normativa` | ConsultaNormativa, DocumentoFuente |
| RendicionCuentas | Supporting | Informe de ejecución por convenio | `rendicion` | InformeEjecucion |
| IdentidadAuditoria | Generic | Organizaciones, usuarios y bitácora | `identidad` | RegistroAuditoria |

Las dependencias son las declaradas en el modelo: GestionFondos entrega saldo y vigencia a EjecucionGastos, EjecucionGastos publica `GastoConfirmado` para RendicionCuentas, y AsistenciaIA publica `PropuestaEmitida`. AsesoriaNormativa no depende de otro contexto. La auditoría es transversal.

::: {custom-style="Figura"}
![](assets/fig-01-contextos.png){width=13cm}
:::

::: {custom-style="Pie de figura"}
Figura 1 — Mapa de contextos y dependencias. La línea discontinua marca la auditoría transversal de IdentidadAuditoria.
:::

## 3.2 Vista de contenedores

El despliegue usa cuatro servicios de Docker Compose. La API y el servidor MCP son procesos separados; el MCP no tiene credenciales de base de datos.

| Contenedor | Puerto | Tecnología | Acceso a datos |
| :--- | :--- | :--- | :--- |
| `web` | 8080 | React 18 y Vite sobre nginx | Solo HTTP a la API |
| `api` | 8000 | FastAPI, SQLAlchemy 2 async | PostgreSQL con asyncpg |
| `mcp` | 8001 | SDK Python `mcp` (streamable-http y stdio) | Ninguno; solo HTTP a la API |
| `db` | 5432 | PostgreSQL 16 con pgvector | Esquemas por contexto |

::: {custom-style="Figura"}
![](assets/fig-02-contenedores.png){width=13cm}
:::

::: {custom-style="Pie de figura"}
Figura 2 — Vista de contenedores. El agente de IA entra solo por el servidor MCP; ningún cliente llega a PostgreSQL sin pasar por la API.
:::

## 3.3 Fronteras entre módulos

`skills/arch-guard` verifica las fronteras con análisis estático de AST, sin IA. En esta entrega, las seis reglas dieron cero violaciones. Para comprobar que la verificación detecta, se aplicaron mutaciones sobre una copia.

| Regla | Qué verifica | Resultado | Mutación que la hizo fallar |
| :--- | :--- | :---: | :--- |
| B1 | Ningún contexto importa `domain` ni `application` de otro | 0 | M1: `rendicion_cuentas` importa `domain` de `gestion_fondos` |
| B2 | Routers sin `infrastructure` de contextos | 0 | Refactor de ocho routers a `api/composition.py` |
| B3 | SDK del LLM solo en adaptadores de `infrastructure` | 0 | No mutada |
| B4 | `financia_mcp` sin SQLAlchemy ni `infrastructure` | 0 | M4: `server.py` importa `sqlalchemy` |
| B5 | OpenAPI y herramientas MCP coinciden con el código | 0 | M2: endpoint sin contrato |
| B6 | Tablas de negocio con `organizacion_id` filtrado | 0 | M3 y M3-bis: columna eliminada y consulta sin filtro |

## 3.4 Código tradicional e IA

El Entregable 2 mezcla componentes deterministas y componentes de IA. Los primeros se prueban con pruebas automáticas. Los segundos delegan en un modelo y se validan con esquemas, umbrales y pruebas de contrato. La IA nunca escribe datos: solo propone (constitución, principio III).

| Componente | Naturaleza | Ubicación |
| :--- | :--- | :--- |
| `Dinero` y `NIT` (DV módulo 11) | Tradicional | `shared/domain/` |
| Invariantes INV-CON, INV-GAS, INV-PRO, INV-NOR, INV-INF, INV-AUD | Tradicional (dominio y CHECK en SQL) | `contexts/*/domain` |
| Confirmación con bloqueo optimista y reintentos | Tradicional | `api/composition.py` |
| Máquina de estados del asistente | Tradicional, sin LLM | `asistencia_ia/application/flujo.py` |
| Cadena de resiliencia (timeout, 1/2/4 s, circuito) | Tradicional | `asistencia_ia/infrastructure/resilient_provider.py` |
| Búsqueda por coseno y umbral 0,75 | Tradicional sobre vectores | `asesoria_normativa/` |
| Extracción de proveedor, NIT, fecha, valor e ítems con Confianza | **IA** (Gemini, `extraccion@1.0.0`) | `asistencia_ia/infrastructure/gemini_provider.py` |
| Redacción de la respuesta normativa anclada | **IA** (LLM), con respaldo extractivo | `asesoria_normativa/infrastructure/generacion.py` |
| Embeddings de fragmentos y consultas (768 dimensiones) | **IA** (`gemini-embedding-001`) | `asesoria_normativa/infrastructure/embeddings.py` |

## 3.5 Cinco decisiones clave

Se eligieron cinco decisiones de `docs/e2/DECISIONES.md` por su efecto sobre el sistema: AD-01 define la estructura, AD-02 y AD-07 separan la IA de la confirmación, y AD-05 y AD-06 garantizan la consistencia bajo fallo y concurrencia. AD-03 (outbox) y AD-04 (PostgreSQL como único almacén) quedan en `DECISIONES.md`.

| Decisión | Alternativa descartada | Consecuencia que el informe debe conocer |
| :--- | :--- | :--- |
| **AD-01** Monolito modular | Seis microservicios con broker | Una transacción ACID confirma el gasto y el saldo. El acoplamiento se controla con arch-guard. |
| **AD-02** Gemini detrás de `LLMProvider` | GPT-4o-mini, Llama autoalojado, Claude Sonnet | Dependencia externa. Modelo configurable (`GEMINI_MODEL`); vigente `gemini-3.5-flash-lite` por decisión de la sesión C13. |
| **AD-05** Resiliencia con reintentos, circuito e idempotencia | Reintento simple o cola | Reintentos y circuito verificados (NFR-06). La extracción se ejecuta dentro del request, no fuera como dice AD-05 (L-06). |
| **AD-06** Bloqueo optimista con `version` | `SELECT ... FOR UPDATE` o Redis | Cumple la invariante de NFR-11. Con 50 confirmaciones simultáneas, el P95 supera los 300 ms de NFR-01. |
| **AD-07** Máquina de estados explícita | LangGraph o función secuencial | El agente solo propone. AD-07 cita un LangGraph del E1 que está en un PDF fuera del repositorio (L-06). |

## 3.6 Tabla comparativa frente a las metas de rendimiento

La tabla compara cada decisión con la meta del Entregable 1 y con el resultado de la medición C12 (`evidence/e2/nfr-mediciones.md`).

| Decisión | Meta del E1 | Resultado medido | Veredicto |
| :--- | :--- | :--- | :--- |
| AD-01 | NFR-01: P95 ≤ 300 ms, P99 ≤ 800 ms a 20 RPS, 10 min | P95 32,38 ms; P99 79,61 ms; 0 % de 5xx en 12.000 peticiones | Cumple. La carga combinada con el asistente (NFR-04) sigue parcial. |
| AD-02 | NFR-02: P95 ≤ 6.000 ms; P99 ≤ 10.000 ms; primer token ≤ 2.000 ms | P95 3.510,58 ms; P99 6.520,83 ms en 20 consultas reales | P95 y P99 cumplen. El primer token no se mide. |
| AD-05 | NFR-06: reintentos 1, 2 y 4 s; circuito tras 5 fallos en 60 s; aviso ≤ 1.000 ms | Esperas de 1,009, 2,015 y 4,007 s; aviso de 1,115 ms | Reintentos y circuito cumplen. **El aviso no cumple.** El archivo de evidencia dice «Cumple»; ese veredicto es incorrecto. |
| AD-06 | NFR-11: 0 sobre-ejecuciones con 50 confirmaciones | 10 aceptadas y 40 `SOBRE_EJECUCION`; saldo 0,00; P95 de 644 ms | Cumple la invariante. El P95 bajo contención supera 300 ms. |
| AD-07 | NFR-02 y NFR-06 sin runtime de grafo | Sin medición aislada | Sin dato propio. |

La medición C12 usó `gemini-3.5-flash-lite`, el modelo vigente. Sus cifras no valen para `gemini-2.5-flash`.

# 4. Diseño Detallado

## 4.1 Modelo de datos

El modelo físico está en `specs/007-prototipo-financia/data-model.md`. Usa PostgreSQL 16 con la extensión pgvector y se organiza en siete esquemas: seis por contexto (`identidad`, `fondos`, `ejecucion`, `asistencia`, `normativa` y `rendicion`) y `shared` para las tablas técnicas. En total son 19 tablas: 16 de negocio y 3 técnicas. La figura 3 muestra las 16 de negocio. Las referencias entre contextos (por ejemplo, `gastos.rubro_id` hacia `fondos.rubros`) son lógicas y se validan en la aplicación.

Las invariantes se aplican en tres capas. El dominio las valida al ejecutar un caso de uso; `CHECK` y triggers de la base las repiten (por ejemplo, `rubros.ejecutado <= rubros.tope`); y las pruebas de integración comprueban el resultado. La inmutabilidad de propuestas, informes, documentos y bitácora se implementa con triggers `BEFORE UPDATE OR DELETE`.

::: {custom-style="Figura"}
![](assets/fig-03-er.png){width=9cm}
:::

::: {custom-style="Pie de figura"}
Figura 3 — Diagrama entidad-relación de las 16 tablas de negocio. Las líneas punteadas son referencias lógicas entre contextos, sin llave foránea.
:::

## 4.2 Diccionario de tablas

| Tabla | Contexto | Propósito | Restricciones clave |
| :--- | :--- | :--- | :--- |
| `identidad.organizaciones` | IdentidadAuditoria | Raíz del tenant | Nombre no vacío |
| `identidad.usuarios` | IdentidadAuditoria | Usuarios por organización | Único por (organización, email); rol en tesorero, director o admin |
| `identidad.registros_auditoria` | IdentidadAuditoria | Bitácora de solo anexado | Trigger que rechaza UPDATE y DELETE (INV-AUD-01) |
| `fondos.donantes` | GestionFondos | Donantes de la ESAL | Único por (organización, NIT); NIT de 10 dígitos con DV en el dominio |
| `fondos.convenios` | GestionFondos | Convenio con monto, vigencia y porcentaje administrativo | Monto ≥ 0; inicio ≤ fin; `version` para bloqueo optimista (AD-06) |
| `fondos.rubros` | GestionFondos | Línea presupuestal con tope y ejecutado | `ejecutado <= tope` (INV-CON-02); código único por convenio |
| `ejecucion.gastos` | EjecucionGastos | Gasto en estado Propuesto, Confirmado o Anulado | Coherencia de estado en CHECK; Confirmado protegido por trigger (INV-GAS-02) |
| `ejecucion.soportes` | EjecucionGastos | Archivo PDF, JPG o PNG en `bytea` | Un soporte por gasto; tamaño ≤ 10.485.760 bytes; SHA-256 |
| `asistencia.propuestas_extraccion` | AsistenciaIA | Propuesta inmutable con modelo y versión de prompt | Trigger de inmutabilidad (INV-PRO-01); saldo resultante ≥ 0 |
| `asistencia.propuesta_campos` | AsistenciaIA | Campo extraído con su Confianza | Único por (propuesta, campo); confianza entre 0 y 1 |
| `normativa.documentos_fuente` | AsesoriaNormativa | Versión de un documento del corpus | Único por (título, versión); inmutable (INV-DOC-01) |
| `normativa.fragmentos` | AsesoriaNormativa | Fragmento con su embedding | `vector(768)` con índice HNSW de coseno; corpus global sin `organizacion_id` |
| `normativa.consultas_normativas` | AsesoriaNormativa | Consulta con respuesta Fundamentada o SinFundamento | Umbral fijo 0,750; coherencia con INV-NOR-01 |
| `normativa.citas` | AsesoriaNormativa | Cita con versión y snapshot del texto | Puntaje > 0,750; único por (consulta, fragmento) |
| `rendicion.informes_ejecucion` | RendicionCuentas | Informe PDF inmutable por convenio y fecha de corte | Único por (organización, convenio, fecha de corte); total igual a la suma de líneas (INV-INF-01) |
| `rendicion.lineas_informe` | RendicionCuentas | Gasto confirmado incluido en el informe | Único por (informe, gasto); snapshot del soporte |
| `shared.idempotency_keys` | Transversal | Idempotencia de mutaciones | Único por (organización, clave); expira en 24 h |
| `shared.outbox_eventos` | Transversal | Bandeja de eventos de dominio | `event_id` único; `published_at` nulo mientras no se publique |
| `shared.eventos_consumidos` | Transversal | Deduplicación por consumidor | Clave primaria (consumidor, evento) |

## 4.3 Contratos de API

El contrato es `specs/007-prototipo-financia/contracts/openapi.yaml` (OpenAPI 3.1). Define 29 operaciones: 25 de negocio bajo `/api/v1` y 4 sondas de plataforma. Cada operación declara sus permisos en `x-permisos`. Las mutaciones aceptan `Idempotency-Key`. Los errores siguen Problem Details (RFC 9457) con `codigo`, `request_id` y `trace_id`.

| Método | Ruta | Requisito | Nota |
| :--- | :--- | :--- | :--- |
| GET | `/health`, `/ready` | Plataforma | Sondas de vida y de PostgreSQL con pgvector |
| GET | `/api/v1/salud`, `/api/v1/listo` | Plataforma | Salud del proceso; disponibilidad de base de datos y proveedor LLM |
| GET, POST | `/api/v1/donantes` | RF-01 | Alta con NIT validado y único |
| GET | `/api/v1/donantes/{donanteId}` | RF-01 | Consulta por organización |
| GET, POST | `/api/v1/convenios` | RF-02, RF-15 | Alta con rubros, topes y porcentaje administrativo |
| GET | `/api/v1/convenios/{convenioId}` | RF-02, RF-07 | Rubros con saldos |
| GET | `/api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo` | RF-05, RF-12 | Saldo disponible y versión |
| POST | `/api/v1/convenios/{convenioId}/informes` | RF-11 | Informe por convenio y fecha de corte |
| GET, POST | `/api/v1/gastos` | RF-03, RF-06 | Listado con filtros; alta multipart con soporte (estado Propuesto) |
| POST | `/api/v1/soportes` | RF-03 | Carga del soporte y creación del Gasto Propuesto |
| GET | `/api/v1/gastos/{gastoId}` | RF-03, RF-04 | Gasto, soporte y propuesta |
| POST | `/api/v1/gastos/{gastoId}/extraccion` | RF-04 | Solicita o reintenta la extracción; responde 202 |
| POST | `/api/v1/gastos/{gastoId}/propuesta` | RF-04, RF-05 | Extrae y propone convenio y rubro sin confirmar |
| POST | `/api/v1/gastos/{gastoId}/confirmacion` | RF-06, RF-07, RF-15 | Requiere `gastos:write` (humano) |
| POST | `/api/v1/gastos/{gastoId}/anulacion` | RF-14 | Motivo obligatorio; libera saldo |
| GET, POST | `/api/v1/informes` | RF-11 | Listado y emisión del informe |
| GET | `/api/v1/informes/{informeId}` | RF-11 | Detalle del informe emitido |
| GET | `/api/v1/informes/{informeId}/pdf` | RF-11 | Descarga del PDF inmutable |
| POST | `/api/v1/asistente/flujo` | RF-04, RF-05, RF-12 | Máquina de estados del asistente (AD-07) |
| POST | `/api/v1/consultas-normativas` | RF-08, RF-09 | Respuesta con citas o SinFundamento |
| GET | `/api/v1/consultas-normativas/{consultaId}` | RF-08, RF-10 | Consulta y citas con versión |
| GET | `/api/v1/auditoria`, `/api/v1/auditoria/{registroId}` | RF-13 | Bitácora de solo anexado |

Los códigos de error del glosario tienen estado HTTP fijo en el contrato de MCP (`contracts/mcp-tools.md` §3.1) y en `src/financia/api/errors.py`:

| Código | HTTP | Condición |
| :--- | :---: | :--- |
| `SOBRE_EJECUCION` | 409 | La confirmación dejaría el saldo del rubro negativo |
| `GASTO_CONFIRMADO_INMUTABLE` | 409 | Se intenta editar un gasto confirmado |
| `CONFLICTO_CONCURRENCIA` | 409 | El bloqueo optimista no se aplicó tras los reintentos |
| `FUERA_DE_VIGENCIA` | 422 | La fecha del soporte está fuera de la vigencia |
| `LIMITE_ADMINISTRATIVO` | 422 | El gasto administrativo supera el porcentaje pactado |
| `SOPORTE_INVALIDO` | 422 | Formato distinto de PDF, JPG o PNG, o tamaño mayor de 10 MB |
| `SIN_PERMISO` | 403 | Confirmación sin scope humano `gastos:write` |
| `LLM_NO_DISPONIBLE` | 503 | Extracción no disponible; el gasto queda Propuesto |

## 4.4 Eventos de dominio

Los eventos se definen en `specs/007-prototipo-financia/contracts/eventos.md` con un sobre común (`eventId`, `eventType`, `eventVersion`, `occurredAt`, `aggregateType`, `aggregateId`, `organizacionId`, `requestId`, `traceId`, `payload`). Ningún payload contiene datos personales ni contenido de soportes.

| Evento | Origen | Payload principal | Consumidores previstos | Estado en el código |
| :--- | :--- | :--- | :--- | :--- |
| `GastoConfirmado` v1 | EjecucionGastos, en la transacción de la confirmación | `gastoId`, `convenioId`, `rubroId`, `valor`, `fechaSoporte`, `confirmadoPor`, `versionConvenio`, `saldoRubroResultante`, `registroAuditoriaId` | RendicionCuentas; IdentidadAuditoria | Se escribe en `shared.outbox_eventos`. El despachador no existe y ningún evento se publica. |
| `PropuestaEmitida` v1 | AsistenciaIA, al terminar la extracción | `propuestaId`, `gastoId`, `modelo`, `versionPrompt`, `campos` con confianza, `saldoResultante` | IdentidadAuditoria; EjecucionGastos; AsistenciaIA | Igual que el anterior. |

## 4.5 Herramientas MCP

El servidor `financia-mcp` expone exactamente cinco herramientas (`tools/list` verificado en PL-08). Cada una llama a la API con el token de servicio y las cabeceras de identidad; ninguna abre PostgreSQL. El agente nunca recibe `gastos:write`.

| Herramienta | Permisos | Entrada obligatoria | Salida principal | Errores que devuelve |
| :--- | :--- | :--- | :--- | :--- |
| `registrar_gasto` | `gastos:propose` si `confirmar=false`; `gastos:write` si `confirmar=true` | `convenioId`, `valor`, `fechaSoporte`, `proveedor`, `soporte` (base64, ≤ 10 MB) | `gastoId`, `estado`, `propuesta`, `saldoRubro`, `registroAuditoriaId`, `aviso` | `SOPORTE_INVALIDO`, `SIN_PERMISO`, `SOBRE_EJECUCION`; `aviso` si el LLM no responde |
| `consultar_saldo_rubro` | `fondos:read` | `convenioId`, `rubroId` | `tope`, `ejecutado`, `saldoDisponible`, `limiteAdministrativo`, vigencia y `version` | `NO_ENCONTRADO` |
| `listar_gastos` | `gastos:read` | Ninguna; filtros opcionales de convenio, rubro, estado, fechas y paginación | `items`, `page`, `pageSize`, `total` | `SOLICITUD_INVALIDA` |
| `generar_informe` | `informes:generate` | `convenioId`, `fechaCorte` | `informeId`, `total`, `lineas`, `saldos`, `hashPdf`, `pdfBase64` | `NO_ENCONTRADO`, `SOLICITUD_INVALIDA` |
| `buscar_normativa` | `normativa:read` | `pregunta` (1 a 1.000 caracteres) | `consultaId`, `estadoRespuesta`, `respuesta`, `umbralRelevancia` (0,75), `mejorPuntaje`, `citas` | `LLM_NO_DISPONIBLE`, `SOLICITUD_INVALIDA` |

El contrato de cada herramienta y la matriz de permisos están en `specs/007-prototipo-financia/contracts/mcp-tools.md`. Cuando el agente pide `confirmar=true`, el servidor responde `403 SIN_PERMISO` sin llamar a la API; así se cumple la constitución (principio III) sin una sexta herramienta de confirmación.

## 4.6 Diagramas de secuencia

### 4.6.1 Confirmación con bloqueo de sobre-ejecución

La confirmación es la única operación que mueve saldo. La figura 4 muestra el orden real del código: primero la idempotencia, luego el lock por organización, la validación de vigencia y límite administrativo, el registro de ejecución con bloqueo optimista y, por último, la transacción que escribe gasto, auditoría y outbox. Si la invariante INV-CON-02 falla, el gasto sigue Propuesto y el saldo no cambia. Si otra transacción modificó el convenio, el caso de uso relee el convenio, vuelve a validar la invariante y reintenta hasta tres veces.

::: {custom-style="Figura"}
![](assets/fig-04-secuencia-confirmacion.png){width=13cm}
:::

::: {custom-style="Pie de figura"}
Figura 4 — Secuencia de la confirmación de un gasto con bloqueo de sobre-ejecución y reintento por conflicto de versión.
:::

### 4.6.2 Extracción y propuesta con Gemini

La figura 5 describe el flujo que se ejecuta hoy. Crear el gasto (`POST /api/v1/gastos` o `POST /api/v1/soportes`) no extrae nada. La extracción la dispara `POST /api/v1/gastos/{gastoId}/propuesta` y ocurre dentro de ese mismo request, de modo que el tiempo de respuesta incluye la cadena de reintentos. Esta diferencia frente a AD-05 se analiza en `06-limitaciones.md` (L-06).

::: {custom-style="Figura"}
![](assets/fig-05-secuencia-extraccion.png){width=13cm}
:::

::: {custom-style="Pie de figura"}
Figura 5 — Extracción y propuesta con Gemini: cadena de resiliencia, validación estructurada y degradación al registro manual.
:::

### 4.6.3 Consulta normativa con citas y SinFundamento

La figura 6 muestra la ruta de `ResponderConsulta`. El umbral es estricto: un fragmento con puntaje exactamente 0,75 no fundamenta una respuesta. Cuando nada lo supera, la respuesta es fija, no se llama al LLM y la consulta se guarda como SinFundamento sin citas. Si el embedding falla o el corpus no tiene vectores utilizables, la recuperación pasa a búsqueda léxica y el motivo queda en el log.

::: {custom-style="Figura"}
![](assets/fig-06-secuencia-consulta.png){width=13cm}
:::

::: {custom-style="Pie de figura"}
Figura 6 — Consulta normativa: recuperación, umbral 0,75, generación anclada, citas y respuesta SinFundamento.
:::

## 4.7 Estados del gasto

Un gasto pasa de Propuesto a Confirmado solo con la confirmación humana. Un rechazo por sobre-ejecución, vigencia o límite administrativo lo deja en Propuesto, sin borrarlo. Confirmado puede pasar a Anulado con motivo, y Anulado es terminal. Los informes, las consultas y las propuestas son inmutables una vez emitidos (`data-model.md` §12).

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

# Fuentes

Fuentes de verdad, en orden de precedencia:

1. `.specify/memory/constitution.md`, versión 1.1.0 (principios I a VI y reglas E2-01 a E2-05).
2. `docs/specs/sdd/domain-model.yaml` y `docs/specs/sdd/requirements.yaml` (RF-01 a RF-15, NFR-01 a NFR-11, glosario e INV-xxx).
3. `specs/007-prototipo-financia/` (`plan.md`, `data-model.md`, `research.md`, `tasks.md`, `quickstart.md`, `spec.md` y `contracts/`).
4. `docs/e2/DECISIONES.md` (AD-01 a AD-07).
5. `docs/specs/features/*.feature` (diez archivos, 42 escenarios etiquetados).

Evidencia y registros: `evidence/e2/` (28 archivos, incluido `c13-reporte.md` con las salidas de verificación de esta entrega), `docs/specs/prompt-logbook-2.md` (sesiones PL-01 a PL-13), `docs/specs/rtm.md` y `docs/specs/rtm.csv`, `skills/arch-guard/` y `skills/bdd-pytest-sync/` (con sus `REVISION.md`), y el historial de git de `entregable-2` desde `6ad70db` hasta `253d887`.

Referencias técnicas: RFC 9457 (Problem Details), especificación OpenAPI 3.1 y sintaxis Mermaid para las figuras de `docs/e2/assets/`. Las figuras se renderizaron con mermaid.ink porque no había Node.js en el equipo.
