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

# 1. Equipo del Grupo 3

El Grupo 3 de ISIA 2026-II desarrolló FinancIA en dos entregables. Esta sección identifica a los cuatro integrantes, su usuario de GitHub y el rol técnico que lideró en el Entregable 2. Los correos institucionales no se incluyen en esta versión, por decisión del equipo.

| Integrante | Rol técnico que lideró en el E2 | Usuario de GitHub |
| :--- | :--- | :--- |
| Sebastián | Arquitectura, agente y servidor MCP | |
| Jonathan | Modelo de datos, dominio en código y arch-guard | |
| Juan David | API, contratos y bdd-pytest-sync | |
| Diego | IA, RAG, observabilidad, mediciones e informe | |

## 1.1 Áreas de cada integrante

- **Sebastián** dirigió la arquitectura del monolito modular (AD-01), la frontera de contextos y el agente que solo propone. Sus artefactos principales son `src/financia_mcp/`, la máquina de estados `src/financia/contexts/asistencia_ia/application/flujo.py` (AD-07) y las decisiones de `docs/e2/DECISIONES.md`.
- **Jonathan** dirigió el modelo físico y el dominio. Sus artefactos son `specs/007-prototipo-financia/data-model.md`, los agregados de `src/financia/contexts/*/domain` y la Skill `skills/arch-guard`.
- **Juan David** dirigió la API y los contratos (E2-02). Sus artefactos son `specs/007-prototipo-financia/contracts/`, `src/financia/api/` y la Skill `skills/bdd-pytest-sync`.
- **Diego** dirigió la parte de IA: extracción con Gemini, RAG normativo, observabilidad, mediciones NFR y este informe. Sus artefactos son `src/financia/contexts/asistencia_ia/`, `src/financia/contexts/asesoria_normativa/`, `src/financia/shared/observability/`, `scripts/load_test.py` y `docs/e2/`.

## 1.2 Nota sobre la atribución en el historial

Los 14 commits del Entregable 2 (desde `6b3a0f7` hasta `841753d`) tienen como autor de git a `DiegoPhd`, incluidos los que tocan dominio y API. El historial no permite, por tanto, comprobar quién escribió cada parte. La asignación de roles de esta sección procede de la organización del grupo y no del historial de git. La bitácora `docs/specs/prompt-logbook-2.md` registra el trabajo por sesión, pero no por integrante.

# 2. Resumen de FinancIA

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

# 3. Arquitectura

## 3.1 Mapa de contextos

FinancIA es un monolito modular con seis bounded contexts (AD-01). Cada contexto vive en `src/financia/contexts/<contexto>/{domain,application,infrastructure}` y tiene su propio esquema de PostgreSQL. Las referencias entre contextos son por identificador y sin llave foránea; la regla E2-03 prohíbe que un contexto importe `domain` o `application` de otro.

| Contexto | Tipo (domain-model.yaml) | Responsabilidad | Esquema | Agregados |
| :--- | :--- | :--- | :--- | :--- |
| GestionFondos | Core | Donantes, convenios, rubros, topes y saldo | `fondos` | Donante, Convenio (con Rubro) |
| EjecucionGastos | Core | Gastos, soportes, imputación, confirmación y anulación | `ejecucion` | Gasto, Soporte |
| AsistenciaIA | Supporting (capa anticorrupción frente al LLM) | Extracción y propuesta de imputación; nunca confirma | `asistencia` | PropuestaExtraccion |
| AsesoriaNormativa | Supporting | Corpus versionado, recuperación y citas | `normativa` | ConsultaNormativa, DocumentoFuente |
| RendicionCuentas | Supporting | Informe de ejecución por convenio en PDF | `rendicion` | InformeEjecucion |
| IdentidadAuditoria | Generic | Organizaciones, usuarios y bitácora | `identidad` | RegistroAuditoria (núcleo compartido) |

La figura 1 muestra las dependencias declaradas en `domain-model.yaml`: GestionFondos entrega saldo y vigencia a EjecucionGastos; EjecucionGastos publica `GastoConfirmado` para RendicionCuentas; AsistenciaIA publica `PropuestaEmitida`. AsesoriaNormativa no depende de otro contexto y se consume solo desde el servidor MCP.

::: {custom-style="Figura"}
![](assets/fig-01-contextos.png){width=15cm}
:::

::: {custom-style="Pie de figura"}
Figura 1 — Mapa de contextos y dependencias entre bounded contexts. La línea discontinua marca la auditoría transversal de IdentidadAuditoria.
:::

## 3.2 Vista de contenedores

El despliegue usa cuatro servicios de Docker Compose. La API y el servidor MCP son procesos separados; el MCP no tiene credenciales de base de datos.

| Contenedor | Puerto | Tecnología | Acceso a datos |
| :--- | :--- | :--- | :--- |
| `web` | 8080 (contenedor 80) | React 18 y Vite, servido con nginx | Solo HTTP a la API |
| `api` | 8000 | FastAPI, SQLAlchemy 2 async y uvicorn | PostgreSQL con asyncpg |
| `mcp` | 8001 | SDK Python `mcp` (streamable-http y stdio) | Ninguno; solo HTTP a la API |
| `db` | 5432 | PostgreSQL 16 con pgvector | Esquemas por contexto |

::: {custom-style="Figura"}
![](assets/fig-02-contenedores.png){width=15cm}
:::

::: {custom-style="Pie de figura"}
Figura 2 — Vista de contenedores. El agente de IA entra únicamente por el servidor MCP; ningún cliente llega a PostgreSQL sin pasar por la API.
:::

## 3.3 Fronteras entre módulos

Las fronteras se verifican con `skills/arch-guard/scripts/arch_guard.py`, un análisis estático de AST que no usa IA. La ejecución de esta sesión dio cero violaciones en las seis reglas. La capacidad de detección se probó con mutaciones sobre una copia del repositorio.

| Regla | Qué verifica | Resultado (2026-12-07) | Mutación que la hizo fallar |
| :--- | :--- | :---: | :--- |
| B1 | Ningún contexto importa `domain` ni `application` de otro | 0 | M1: `rendicion_cuentas` importa `domain` de `gestion_fondos` |
| B2 | Los routers de `api` no importan `infrastructure` de un contexto | 0 | No mutada en la revisión |
| B3 | El SDK del LLM solo aparece en adaptadores de `infrastructure` | 0 | No mutada en la revisión |
| B4 | `financia_mcp` no importa SQLAlchemy ni `infrastructure` | 0 | M4: `server.py` importa `sqlalchemy` |
| B5 | Endpoints OpenAPI y herramientas MCP coinciden con el código (método y ruta) | 0 | M2: endpoint sin contrato |
| B6 | Toda tabla de negocio tiene `organizacion_id` y sus lecturas lo filtran | 0 | M3 y M3-bis: columna eliminada y consulta sin filtro |

Las mutaciones provienen de `skills/arch-guard/REVISION.md` y no se repitieron en esta sesión. Para B2 y B3 no hay mutación registrada; su cumplimiento se mide solo por el resultado del análisis.

## 3.4 Código tradicional e IA

El Entregable 2 separa dos clases de componentes. Los primeros son deterministas y se prueban con pruebas automáticas. Los segundos delegan en un modelo y se validan con esquemas, umbrales y pruebas de contrato. En ningún caso la IA escribe datos: solo propone (constitución, principio III).

| Componente | Naturaleza | Ubicación |
| :--- | :--- | :--- |
| `Dinero` (decimal de 2 posiciones, no negativo) y `NIT` (DV módulo 11) | Tradicional | `src/financia/shared/domain/` |
| Invariantes INV-CON, INV-GAS, INV-PRO, INV-DOC, INV-INF e INV-AUD | Tradicional (dominio y restricciones CHECK en SQL) | `contexts/*/domain`, `contexts/*/infrastructure` |
| Confirmación con bloqueo optimista y reintentos de 10, 20 y 40 ms | Tradicional | `api/composition.py`, `gestion_fondos/infrastructure` |
| Outbox e idempotencia | Tradicional | `shared/infrastructure/outbox.py`, `idempotency.py` |
| Máquina de estados del asistente (AD-07) | Tradicional, sin LLM | `asistencia_ia/application/flujo.py` |
| Cadena de resiliencia: timeout, reintentos 1/2/4 s y circuito | Tradicional | `asistencia_ia/infrastructure/resilient_provider.py`, `circuit_breaker.py` |
| Búsqueda por coseno en pgvector y umbral estricto 0,75 | Tradicional sobre vectores | `asesoria_normativa/infrastructure/rag_repository.py`, `application/lexico.py` |
| Extracción de proveedor, NIT, fecha, valor e ítems con Confianza | **IA** (Gemini, prompt `extraccion@1.0.0`) | `asistencia_ia/infrastructure/gemini_provider.py` |
| Redacción de la respuesta normativa anclada en fragmentos | **IA** (LLM), con respaldo extractivo determinista si falla | `asesoria_normativa/infrastructure/generacion.py` |
| Embeddings de fragmentos y de la pregunta (768 dimensiones) | **IA** (`gemini-embedding-001`) | `asesoria_normativa/infrastructure/embeddings.py` |
| `arch-guard`, `bdd-pytest-sync` y `rtm-audit` | Tradicional (verificadores externos al modelo) | `skills/` y `.claude/skills/` |

## 3.5 Decisiones arquitectónicas AD-01 a AD-06

El documento `docs/e2/DECISIONES.md` registra las decisiones con alternativas, consecuencias y NFR habilitados. La tabla resume su núcleo. AD-07 aparece porque el Entregable 2 la usa para justificar el flujo del asistente.

| Decisión | Alternativa descartada | Consecuencia que el informe debe conocer |
| :--- | :--- | :--- |
| AD-01 Monolito modular | Seis microservicios con broker y seis bases | Una transacción ACID confirma el gasto y el saldo. El acoplamiento se controla con arch-guard. |
| AD-02 Gemini detrás de `LLMProvider` | GPT-4o-mini, Llama autoalojado, Claude Sonnet | Dependencia de un proveedor externo. El modelo es configurable (`GEMINI_MODEL`); el valor vigente es `gemini-3.5-flash-lite`, decisión de la sesión C13. |
| AD-03 Eventos con outbox en PostgreSQL | Broker (Kafka o RabbitMQ) o llamadas síncronas | El evento se escribe en la misma transacción. El despachador que lo publica no está implementado (L-02). |
| AD-04 PostgreSQL 16 + pgvector como único almacén | MongoDB y Qdrant junto a PostgreSQL | Una sola copia de seguridad. Soportes en `bytea` con límite de 10 MB. |
| AD-05 Resiliencia con reintentos, circuito e idempotencia | Reintento simple o cola de trabajos | Reintentos y circuito verificados (NFR-06). La extracción se ejecuta dentro del request, no fuera de él como describe AD-05 (L-06). |
| AD-06 Bloqueo optimista con `version` | `SELECT ... FOR UPDATE` o Redis | Cumple la invariante de NFR-11. Con 50 confirmaciones simultáneas, el P95 supera los 300 ms de NFR-01. |
| AD-07 Máquina de estados explícita | LangGraph o función secuencial | AD-07 cita un agente LangGraph del E1. Ese diagrama está en el PDF del E1, fuera del repositorio, y no se pudo verificar aquí (L-06). |

## 3.6 Decisión frente a meta de rendimiento: resultado medido

La tabla compara cada decisión con la meta del Entregable 1 y con el resultado de la medición C12 (`evidence/e2/nfr-mediciones.md`). Donde el veredicto original del archivo de evidencia no coincide con el umbral, se indica la corrección.

| Decisión | Meta del E1 (requisito) | Resultado medido | Veredicto |
| :--- | :--- | :--- | :--- |
| AD-01 | NFR-01: P95 ≤ 300 ms, P99 ≤ 800 ms a 20 RPS durante 10 min | P95 32,38 ms; P99 79,61 ms; 20,00 RPS; 0 % de 5xx en 12.000 peticiones | Cumple. La carga combinada con el asistente (NFR-04) sigue parcial. |
| AD-02 | NFR-02: P95 ≤ 6.000 ms; P99 ≤ 10.000 ms; primer token P95 ≤ 2.000 ms | P95 3.510,58 ms; P99 6.520,83 ms en 20 consultas reales, sin errores LLM | P95 y P99 cumplen. El primer token no se mide. |
| AD-03 | NFR-01, NFR-04 y NFR-07 sin broker | 10 eventos `GastoConfirmado` y 10 registros de auditoría en la misma transacción (NFR-11) | Escritura verificada. Sin despachador, no hay entrega de eventos. |
| AD-04 | NFR-01, NFR-05, NFR-07, NFR-09 y NFR-10 | 50 ESAL, 100 convenios y 500 gastos sin 5xx; recuperación léxica en las 20 consultas | Almacén único sostiene la carga. NFR-05, NFR-07, NFR-09 y NFR-10 no se midieron. |
| AD-05 | NFR-06: reintentos 1, 2 y 4 s; circuito tras 5 fallos en 60 s, abierto 30 s; aviso ≤ 1.000 ms | Esperas de 1,009, 2,015 y 4,007 s; circuito abierto con 29,998 s restantes; aviso de 1,115 ms | Reintentos y circuito cumplen. **El aviso no cumple** (1.115 ms > 1.000 ms). El archivo de evidencia marca «Cumple»; ese veredicto es incorrecto. |
| AD-06 | NFR-11: 0 sobre-ejecuciones con 50 confirmaciones simultáneas | 10 aceptadas, 40 `SOBRE_EJECUCION`, saldo 0,00 y versión 10; P95 de 644,24 ms | Cumple la invariante. Con 50 concurrentes sobre la misma organización, el P95 supera los 300 ms de NFR-01. |
| AD-07 | NFR-02 y NFR-06 sin runtime de grafo | No se midió de forma aislada | Sin dato propio; se atribuye solo lo medido en sus rutas. |

La medición de C12 se hizo con `gemini-3.5-flash-lite`, el modelo vigente. Las cifras de NFR-02 valen para ese modelo y no para `gemini-2.5-flash`.

## 3.7 Riesgos abiertos y estado verificado

`DECISIONES.md` registra ocho riesgos con su mitigación prevista. La última columna indica lo que se comprobó en esta sesión, porque la mitigación prevista no siempre está implementada.

| Riesgo | Mitigación prevista | Estado verificado |
| :--- | :--- | :--- |
| Cuota o latencia variable de Gemini | Timeout, reintentos 1, 2 y 4 s, circuito y registro manual | Parcial. Reintentos y circuito medidos; la extracción es síncrona (L-06). |
| Contención del bloqueo optimista | Tres reintentos con backoff, `ejecutado <= tope` y 409 | Verificado con NFR-11: 10 aceptadas y 40 rechazadas. |
| Crecimiento de la base por soportes | Límite de 10 MB, TOAST y migración futura de blobs | Límite de 10 MB en el router (`api/routers/gastos.py:231-235`). La migración no se aplicó. |
| Fugas entre organizaciones | `organizacion_id` obligatorio, RLS y 100 pruebas de aislamiento | Parcial. Filtros y B6 verificados; sin RLS ni la suite de 100 pruebas (L-02). |
| Deriva del umbral RAG 0,75 | Constante de dominio y prueba del borde exacto | Verificado en `config.py:103-109` y `lexico.py:146`. La degradación léxica usa el mismo umbral (L-08). |
| Estado del circuit breaker local | Una sola instancia en el piloto | Vigente. No hay breaker compartido. |
| Crecimiento del flujo más allá de cinco pasos | Tabla de transiciones y puertos para migrar a un motor de flujo | Vigente. La máquina de estados no tiene persistencia. |
| Identidad humana en MCP con cabeceras | JWT en producción; el agente recibe 403 al confirmar | Parcial. El 403 está verificado; JWT no está implementado (L-06). |

# 4. Diseño

## 4.1 Modelo de datos

El modelo físico está en `specs/007-prototipo-financia/data-model.md`. Usa PostgreSQL 16 con la extensión pgvector y se organiza en siete esquemas: seis por contexto (`identidad`, `fondos`, `ejecucion`, `asistencia`, `normativa` y `rendicion`) y `shared` para las tablas técnicas. En total son 19 tablas: 16 de negocio y 3 técnicas. La figura 3 muestra las 16 de negocio. Las referencias entre contextos (por ejemplo, `gastos.rubro_id` hacia `fondos.rubros`) son lógicas y se validan en la aplicación.

Las invariantes se aplican en tres capas. El dominio las valida al ejecutar un caso de uso; `CHECK` y triggers de la base las repiten (por ejemplo, `rubros.ejecutado <= rubros.tope`); y las pruebas de integración comprueban el resultado. La inmutabilidad de propuestas, informes, documentos y bitácora se implementa con triggers `BEFORE UPDATE OR DELETE`.

::: {custom-style="Figura"}
![](assets/fig-03-er.png){width=12cm}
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
![](assets/fig-04-secuencia-confirmacion.png){width=15cm}
:::

::: {custom-style="Pie de figura"}
Figura 4 — Secuencia de la confirmación de un gasto con bloqueo de sobre-ejecución y reintento por conflicto de versión.
:::

### 4.6.2 Extracción y propuesta con Gemini

La figura 5 describe el flujo que se ejecuta hoy. Crear el gasto (`POST /api/v1/gastos` o `POST /api/v1/soportes`) no extrae nada. La extracción la dispara `POST /api/v1/gastos/{gastoId}/propuesta` y ocurre dentro de ese mismo request, de modo que el tiempo de respuesta incluye la cadena de reintentos. Esta diferencia frente a AD-05 se analiza en `06-limitaciones.md` (L-06).

::: {custom-style="Figura"}
![](assets/fig-05-secuencia-extraccion.png){width=15cm}
:::

::: {custom-style="Pie de figura"}
Figura 5 — Extracción y propuesta con Gemini: cadena de resiliencia, validación estructurada y degradación al registro manual.
:::

### 4.6.3 Consulta normativa con citas y SinFundamento

La figura 6 muestra la ruta de `ResponderConsulta`. El umbral es estricto: un fragmento con puntaje exactamente 0,75 no fundamenta una respuesta. Cuando nada lo supera, la respuesta es fija, no se llama al LLM y la consulta se guarda como SinFundamento sin citas. Si el embedding falla o el corpus no tiene vectores utilizables, la recuperación pasa a búsqueda léxica y el motivo queda en el log.

::: {custom-style="Figura"}
![](assets/fig-06-secuencia-consulta.png){width=15cm}
:::

::: {custom-style="Pie de figura"}
Figura 6 — Consulta normativa: recuperación, umbral 0,75, generación anclada, citas y respuesta SinFundamento.
:::

## 4.7 Transiciones de estado

Las transiciones de `specs/007-prototipo-financia/data-model.md` §12 se aplican en el dominio y en la base. El estado terminal de un gasto es Anulado, y los informes, las consultas y las propuestas son inmutables una vez emitidos.

| Entidad | Transición | Condición |
| :--- | :--- | :--- |
| Gasto | nuevo → Propuesto | Alta con soporte válido (`POST /gastos` o `POST /soportes`) |
| Gasto | Propuesto → Confirmado | Confirmación humana con las invariantes cumplidas |
| Gasto | Propuesto → Propuesto | Confirmación rechazada por `SOBRE_EJECUCION`, `FUERA_DE_VIGENCIA` o `LIMITE_ADMINISTRATIVO`; el gasto no se borra |
| Gasto | Confirmado → Anulado | Anulación con motivo; libera el saldo (RF-14) |
| Gasto | Confirmado → Confirmado | Edición rechazada con `GASTO_CONFIRMADO_INMUTABLE` |
| Gasto | Anulado → cualquiera | Rechazo: estado terminal |
| Informe de ejecución | nuevo → Emitido | Inmutable (INV-INF-01) |
| Consulta normativa | nuevo → Fundamentada o SinFundamento | Inmutable; Fundamentada exige una cita y un puntaje mayor que 0,75 (INV-NOR-01) |
| Propuesta de extracción | nuevo → Emitida | Inmutable y sin efecto hasta la confirmación humana (INV-PRO-01) |
| Flujo del asistente | Iniciado → SoporteLeido → Extraido → ImputacionPropuesta → SaldoVerificado → EsperandoConfirmacionHumana | Tabla de transiciones en `flujo.py`. Termina en Bloqueado o Degradado si falla un paso. No escribe efectos contables. |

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

# Fuentes y anexos

## Fuentes de verdad, en orden de precedencia

1. `.specify/memory/constitution.md`, versión 1.1.0 (principios I a VI y reglas E2-01 a E2-05).
2. `docs/specs/sdd/domain-model.yaml` (contextos, agregados, invariantes INV-xxx y glosario) y `docs/specs/sdd/requirements.yaml` (RF-01 a RF-15 y NFR-01 a NFR-11).
3. `specs/007-prototipo-financia/`: `plan.md`, `data-model.md`, `research.md`, `tasks.md`, `quickstart.md`, `spec.md` y `contracts/` (`openapi.yaml`, `mcp-tools.md`, `eventos.md`).
4. `docs/e2/DECISIONES.md` (AD-01 a AD-07).
5. `docs/specs/features/*.feature` (diez archivos, 42 escenarios etiquetados con RF, NFR, `@agg:` y `@bc:`).

## Evidencia y trazabilidad

- `evidence/e2/`: 28 archivos de mediciones, pruebas, registros de llamadas al LLM, matriz BDD y PDF de C9.
- `docs/specs/prompt-logbook-2.md`: bitácora de sesiones PL-01 a PL-13.
- `docs/specs/rtm.csv` y `docs/specs/rtm.md`: matriz de trazabilidad regenerada por `rtm-audit`.
- `skills/arch-guard/` (`SKILL.md`, `scripts/arch_guard.py`, `REVISION.md`) y `skills/bdd-pytest-sync/` (`SKILL.md`, `scripts/bdd_pytest_sync.py`, `REVISION.md`).
- `.claude/skills/rtm-audit/` y `.claude/skills/ddd-bdd-impact/`.
- Historial de git de la rama `entregable-2`, desde `6ad70db` hasta `841753d`.

## Referencias técnicas

- RFC 9457, *Problem Details for HTTP APIs*, formato de los errores de la API y del MCP.
- Especificación OpenAPI 3.1, formato de `openapi.yaml`.
- Mermaid, sintaxis de los diagramas de secuencia, ER y de flujo de `docs/e2/assets/*.mmd`.
- mermaid.ink, servicio usado para renderizar las figuras cuando no hay Node.js (`npx @mermaid-js/mermaid-cli`).

## Anexo A. Verificaciones de la sesión del 7 de diciembre de 2026

### A.1 Historial reciente

```text
841753d feat(medicion): cerrar NFR-01 con 20 RPS durante 10 minutos
9492072 feat(medicion): medir NFR con carga, concurrencia y fallos LLM (C12)
9b142c4 feat(skills): anadir bdd-pytest-sync y cobertura Must de escenarios
eb66084 feat(arch): agregar skill arch-guard y cerrar brechas B2/B3/B5/B6
6210761 feat(informes): PDF inmutable del donante y pantallas mínimas C9
a57ffd6 feat(mcp): exponer cinco herramientas y flujo de agente que solo propone
3f461f5 feat(modelo): actualizar modelo a gemini-3.5-flash-lite en documentación y pruebas
cabfa11 feat(normativa): RAG versionado con citas verificables y SinFundamento
b8f3c17 feat(asistencia-ia): extraccion Gemini y propuesta sin confirmar
5e0b86f feat(api): implementar casos de uso centrales C5
ba5dbc4 feat(domain): implementar modelo DDD y persistencia de los seis contextos
f3da4cf feat(e2): esqueleto ejecutable con API, MCP y stack Docker
b5b3f66 docs(e2): planificar prototipo FinancIA y contratos del Entregable 2
6b3a0f7 docs(e2): elevar constitucion a 1.1.0 y especificar prototipo 007
6ad70db Entregable 1: especificación SDD/BDD de FinancIA
```

El árbol de trabajo estaba limpio antes de empezar (`git status --short` sin salida).

### A.2 Pruebas

```text
pytest -q
113 passed, 1 skipped, 1 warning in 34.53s
SKIPPED [1] tests\integration\test_c6_llm_real.py:48: Prueba real desactivada: requiere RUN_LLM_TESTS=1 y GEMINI_API_KEY con cuota.
```

### A.3 Auditorías

- `arch_guard.py`: 0 violaciones en B1 a B6, código de salida 0. Salida completa en `05-construccion.md`, apartado 5.2.1.
- `bdd_pytest_sync.py --strict`: 24 de 24 escenarios Must con prueba directa, código de salida 0. Salida completa en `05-construccion.md`, apartado 5.2.2.
- `rtm_audit.py` (sin `--write`, para no modificar la matriz):

```text
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
EXIT=0
```

### A.4 Arranque del stack

```text
docker compose up -d --build        → código 0; db, api, mcp y web en estado healthy
GET http://localhost:8000/health    → {"estado":"ok"}
GET http://localhost:8000/ready     → {"estado":"listo","baseDatos":"ok","pgvector":"ok"}
GET http://localhost:8080/          → 200
.venv\Scripts\python.exe scripts\seed.py → código 0
  organizacion_id: 11111111-1111-1111-1111-111111111111
  donantes: 3 | convenios: 5 | rubros: 8 | gastos: 11
```

Los conteos del seed difieren de los que registró PL-04 (dos donantes, dos convenios, cuatro rubros y un gasto). La causa no se investigó.

## Anexo B. Figuras

| Figura | Archivo fuente | Archivo PNG | Sección |
| :-: | :--- | :--- | :--- |
| 1 | `assets/fig-01-contextos.mmd` | `assets/fig-01-contextos.png` | 3.1 |
| 2 | `assets/fig-02-contenedores.mmd` | `assets/fig-02-contenedores.png` | 3.2 |
| 3 | `assets/fig-03-er.mmd` | `assets/fig-03-er.png` | 4.1 |
| 4 | `assets/fig-04-secuencia-confirmacion.mmd` | `assets/fig-04-secuencia-confirmacion.png` | 4.6.1 |
| 5 | `assets/fig-05-secuencia-extraccion.mmd` | `assets/fig-05-secuencia-extraccion.png` | 4.6.2 |
| 6 | `assets/fig-06-secuencia-consulta.mmd` | `assets/fig-06-secuencia-consulta.png` | 4.6.3 |

Los PNG se obtuvieron de mermaid.ink en su resolución por defecto (1447 a 1904 píxeles de ancho según la figura) y se convirtieron a PNG con System.Drawing. Los `.mmd` son la fuente versionada.

## Anexo C. Entregables de la sesión

- `docs/e2/`: secciones `00` a `07`, `reporte.md` (concatenado), `reference.docx`, `CHECKLIST-MAQUETACION.md` y `assets/`.
- `scripts/build_reporte.py`: concatena, convierte y verifica el documento. Sus modos son el build, `--reference` y `--verificar`.
- `grupo-3-e2.docx` en la raíz del repositorio.
- `evidence/e2/c13-reporte.md`: salidas de la construcción y de la verificación.
- `docs/specs/prompt-logbook-2.md`: entrada PL-13.

No se generó ningún PDF en esta sesión. El PDF `evidence/e2/c9-informe-donante.pdf` procede de C9 y no se modificó. La exportación a `grupo-3-e2.pdf` la hace una persona siguiendo la checklist.
