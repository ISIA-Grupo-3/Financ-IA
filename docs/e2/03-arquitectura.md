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
