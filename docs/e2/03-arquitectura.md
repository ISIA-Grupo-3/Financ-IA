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
