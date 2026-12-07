# Implementation Plan: Prototipo funcional de FinancIA (Entregable 2)

**Branch**: `007-prototipo-financia` | **Date**: 2026-12-06 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/007-prototipo-financia/spec.md`

**Fuente de verdad**: `.specify/memory/constitution.md` (v1.1.0),
`docs/specs/sdd/domain-model.yaml` y `docs/specs/sdd/requirements.yaml`. Este
plan no crea requisitos, agregados, términos ni umbrales nuevos: traduce los
RF-01..RF-15 y NFR-01..NFR-11 a decisiones de realización.

## Summary

Se construye una rebanada vertical operable de FinancIA como monolito modular
de seis bounded contexts sobre FastAPI y PostgreSQL 16 con pgvector, con una
SPA React 18/Vite y un servidor MCP propio. El núcleo demuestra el ciclo
Donante → Convenio → Soporte → Propuesta de extracción e imputación →
Confirmación humana → Gasto confirmado → Auditoría → Informe de ejecución, más
la Asesoría Normativa con RAG y citas verificables. Gemini 2.5 Flash se usa
detrás del puerto `LLMProvider`, con adaptador real y adaptador simulado para
pruebas y demostración local. Las metas críticas son NFR-01 (P95 ≤ 300 ms y
P99 ≤ 800 ms a 20 RPS), NFR-06 (reintentos 1, 2, 4 s; circuito abierto 30 s
tras 5 fallos en 60 s) y NFR-11 (0 sobre-ejecuciones con 50 confirmaciones
simultáneas).

**Regla de derivación**: cada endpoint, tabla, herramienta MCP o evento de este
plan se justifica por un RF/NFR o por una necesidad técnica explícitamente
marcada como tal (autenticación, idempotencia, outbox, salud). Ningún artefacto
introduce una regla de negocio nueva.

## Technical Context

**Language/Version**: Python 3.12.x (backend y MCP); JavaScript ES2022 con
React 18.3 y Vite 5 (frontend). SQL PostgreSQL 16.

**Primary Dependencies**: FastAPI 0.115+, Uvicorn, SQLAlchemy 2.0 async,
asyncpg, Alembic, Pydantic 2, pydantic-settings, httpx, google-genai, SDK
Python `mcp`, PyJWT, `pgvector`, ReportLab (PDF), structlog, OpenTelemetry SDK,
`python-multipart`. Frontend: React 18.3, Vite 5, React Router 6, TanStack
Query 5. Pruebas: pytest, pytest-asyncio, pytest-bdd, httpx `AsyncClient`,
Testcontainers (PostgreSQL), `schemathesis`, Vitest y React Testing Library.
Calidad: Ruff, mypy, ESLint, Prettier, `import-linter`. Carga: k6.

**Storage**: PostgreSQL 16 con extensión `vector` como único almacén
(AD-04). Soportes y PDF se guardan como `bytea` con límite de 10 MB; payloads
flexibles en `jsonb`; bitácora de solo anexado; outbox transaccional; claves de
idempotencia. No hay MongoDB, Qdrant, Redis ni broker externo.

**Testing**: pruebas unitarias de dominio, pruebas de integración API/DB,
pruebas de contrato OpenAPI y MCP, pruebas BDD con `pytest-bdd` sobre los
escenarios Gherkin de `docs/specs/features/`, pruebas de aislamiento
multi-tenant, pruebas de concurrencia y scripts k6 para NFR-01, NFR-04 y
NFR-11. Toda prueba declara en su nombre o metadatos el RF/NFR que verifica
(E2-04).

**Target Platform**: contenedores Linux orquestados con Docker Compose
(servicios `postgres`, `api`, `mcp`, `web`); desarrollo local en Windows 11 es
soportado mediante `.venv` y Node 20.

**Project Type**: aplicación web (API REST + SPA + servidor MCP) en un
monorepo; monolito modular, no microservicios.

**Performance Goals**:
- NFR-01: P95 ≤ 300 ms y P99 ≤ 800 ms en la API con 20 RPS sostenidos 10 min.
- NFR-02: P95 ≤ 6.000 ms, P99 ≤ 10.000 ms y primer token P95 ≤ 2.000 ms en el
  asistente con 2 RPS.
- NFR-03: P95 ≤ 12.000 ms y P99 ≤ 20.000 ms en extracción sobre 50 soportes
  de hasta 10 MB.
- NFR-04: 20 RPS API + 2 RPS asistente en paralelo 10 min, 5xx ≤ 0,5 %.
- NFR-11: 0 sobre-ejecuciones con 50 confirmaciones simultáneas.

**Constraints**:
- Dinero `Decimal(14,2)` COP no negativo; se serializa como string decimal para
  no perder precisión.
- NIT de 9 dígitos más dígito de verificación módulo 11, único por
  organización.
- Bloqueo optimista por columna `version` en `Convenio` (AD-06).
- Errores de negocio en Problem Details RFC 9457 con `codigo`, `request_id` y
  `trace_id`.
- Umbral RAG 0,75 aplicado de forma estricta: un Fragmento fundamenta solo si
  su puntaje **supera** 0,75 (INV-NOR-01).
- Logs JSON con `request_id` y `trace_id`, sin datos personales ni contenido de
  documentos.
- TLS ≥ 1.2 en tránsito y AES-256 en reposo (NFR-10).
- Sin secretos en el repositorio: solo `.env` (ignorado) y `.env.example`.
- El agente de IA solo actúa por MCP y nunca escribe directamente en la base de
  datos; la confirmación es humana.

**Scale/Scope**: piloto de 50 ESAL, hasta 5 usuarios por ESAL, 20 RPS en la API
y 2 RPS en el asistente (SUP-01); 8 agregados, 6 contextos, 15 RF, 11 NFR y 42
escenarios Gherkin. Corpus normativo inicial acotado y versionado; soportes
PDF/JPG/PNG de hasta 10 MB (SUP-02); respuestas normativas orientativas
(SUP-03).

## Constitution Check

*GATE: debe pasar antes de Phase 0 y se reevalúa al final de Phase 1.*

| Regla | Resultado | Evidencia en el plan |
| :--- | :--- | :--- |
| I. Especificación como fuente de verdad | PASS | Todos los RF/NFR, agregados, invariantes y términos provienen de los YAML versionados; la tabla de trazabilidad usa exactamente RF-01..RF-15 y NFR-01..NFR-11. |
| II. DDD estricto | PASS | Seis bounded contexts y ocho agregados con sus INV-xxx; `domain`/`application` no se importan entre contextos; el lenguaje ubicuo se conserva en contratos y datos. |
| III. Confirmación humana obligatoria | PASS | El agente solo usa MCP con scopes de propuesta; no existe herramienta MCP de confirmación directa; `registrar_gasto` solo confirma con scope humano `gastos:write`. |
| IV. Sobre-ejecución es error bloqueante | PASS | `SOBRE_EJECUCION` es 409 y la base refuerza `rubros.ejecutado <= rubros.tope`; `FUERA_DE_VIGENCIA` y `LIMITE_ADMINISTRATIVO` también bloquean la confirmación. |
| V. Verificación determinista externa | PASS | `rtm-audit` (A1–A9), validación `yaml.safe_load` del OpenAPI, verificación de la tabla de trazabilidad y scripts k6/pytest versionados. |
| VI. Simplicidad y trazabilidad | PASS | Un solo PostgreSQL, eventos en proceso con outbox, un despliegue de API y uno de MCP; cada NFR tiene prueba y evidencia prevista. |
| E2-01. Generación asistida con revisión humana y evidencia | PASS | La sesión deja `evidence/e2/pl-02-plan.md` con comandos y salida real; el commit lleva tráiler `AI-Session`. |
| E2-02. Contratos primero | PASS | `contracts/openapi.yaml`, `contracts/mcp-tools.md` y `contracts/eventos.md` se generan en Phase 1 antes de cualquier código. |
| E2-03. Fronteras entre contextos y acceso solo por MCP | PASS | Estructura por contexto, `import-linter` en CI, puertos/eventos para comunicación y servidor MCP como único canal del agente. |
| E2-04. Pruebas trazables y cobertura de escenarios Must | PASS | `tasks.md` incluye pruebas nombradas por RF/NFR y `pytest-bdd` ejecuta los 42 escenarios; las historias P1/P2 Must tienen prueba por escenario. |
| E2-05. Medición reproducible de NFR | PASS | `scripts/load/`, `scripts/extraction/`, `scripts/rag/`, `scripts/concurrency/`, `scripts/monitor/`, `scripts/backup/`, `scripts/resilience/`, `scripts/security/` y salidas en `evidence/e2/`. |

**Resultado del gate**: 11/11 PASS, 0 violaciones. No se requiere
`Complexity Tracking` por excepciones; la separación API/MCP/SPA es una
consecuencia de la restricción de acceso solo por MCP, no una violación.

## Project Structure

### Documentation (this feature)

```text
specs/007-prototipo-financia/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── openapi.yaml
│   ├── mcp-tools.md
│   └── eventos.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/
└── financia/
    ├── main.py
    ├── api/
    │   ├── app.py
    │   ├── deps.py
    │   ├── errors.py
    │   ├── middleware.py
    │   ├── schemas/
    │   │   ├── common.py
    │   │   ├── donantes.py
    │   │   ├── convenios.py
    │   │   ├── gastos.py
    │   │   ├── informes.py
    │   │   ├── normativa.py
    │   │   └── auditoria.py
    │   └── routers/
    │       ├── donantes.py
    │       ├── convenios.py
    │       ├── gastos.py
    │       ├── informes.py
    │       ├── normativa.py
    │       ├── auditoria.py
    │       └── salud.py
    ├── contexts/
    │   ├── gestion_fondos/
    │   │   ├── domain/
    │   │   │   ├── donante.py
    │   │   │   ├── convenio.py
    │   │   │   ├── rubro.py
    │   │   │   ├── nit.py
    │   │   │   ├── dinero.py
    │   │   │   ├── periodo_vigencia.py
    │   │   │   └── errors.py
    │   │   ├── application/
    │   │   │   ├── registrar_donante.py
    │   │   │   ├── registrar_convenio.py
    │   │   │   ├── consultar_saldo_rubro.py
    │   │   │   └── ports.py
    │   │   └── infrastructure/
    │   │       ├── models.py
    │   │       ├── repositories.py
    │   │       └── mappers.py
    │   ├── ejecucion_gastos/
    │   │   ├── domain/
    │   │   │   ├── gasto.py
    │   │   │   ├── soporte.py
    │   │   │   ├── imputacion.py
    │   │   │   ├── estado_gasto.py
    │   │   │   ├── events.py
    │   │   │   └── errors.py
    │   │   ├── application/
    │   │   │   ├── registrar_gasto.py
    │   │   │   ├── confirmar_gasto.py
    │   │   │   ├── anular_gasto.py
    │   │   │   ├── listar_gastos.py
    │   │   │   └── ports.py
    │   │   └── infrastructure/
    │   │       ├── models.py
    │   │       ├── repositories.py
    │   │       ├── optimistic_lock.py
    │   │       └── soporte_storage.py
    │   ├── asistencia_ia/
    │   │   ├── domain/
    │   │   │   ├── propuesta_extraccion.py
    │   │   │   ├── campo_extraido.py
    │   │   │   ├── confianza.py
    │   │   │   └── errors.py
    │   │   ├── application/
    │   │   │   ├── extraer_soporte.py
    │   │   │   ├── proponer_imputacion.py
    │   │   │   └── ports.py
    │   │   └── infrastructure/
    │   │       ├── llm_provider.py
    │   │       ├── gemini_provider.py
    │   │       ├── simulated_provider.py
    │   │       ├── resilient_provider.py
    │   │       ├── circuit_breaker.py
    │   │       ├── models.py
    │   │       └── repositories.py
    │   ├── asesoria_normativa/
    │   │   ├── domain/
    │   │   │   ├── consulta_normativa.py
    │   │   │   ├── cita.py
    │   │   │   ├── documento_fuente.py
    │   │   │   └── relevancia.py
    │   │   ├── application/
    │   │   │   ├── responder_consulta.py
    │   │   │   ├── indexar_corpus.py
    │   │   │   └── ports.py
    │   │   └── infrastructure/
    │   │       ├── embeddings.py
    │   │       ├── rag_repository.py
    │   │       ├── corpus_loader.py
    │   │       └── models.py
    │   ├── rendicion_cuentas/
    │   │   ├── domain/
    │   │   │   ├── informe_ejecucion.py
    │   │   │   ├── linea_informe.py
    │   │   │   └── errors.py
    │   │   ├── application/
    │   │   │   ├── generar_informe.py
    │   │   │   └── ports.py
    │   │   └── infrastructure/
    │   │       ├── pdf.py
    │   │       ├── models.py
    │   │       └── repositories.py
    │   └── identidad_auditoria/
    │       ├── domain/
    │       │   ├── organizacion.py
    │       │   ├── usuario.py
    │       │   ├── registro_auditoria.py
    │       │   └── errors.py
    │       ├── application/
    │       │   ├── registrar_auditoria.py
    │       │   ├── consultar_auditoria.py
    │       │   └── ports.py
    │       └── infrastructure/
    │           ├── models.py
    │           ├── repositories.py
    │           └── append_only.py
    └── shared/
        ├── domain/
        │   ├── ids.py
        │   ├── dinero.py
        │   ├── errors.py
        │   └── clock.py
        ├── infrastructure/
        │   ├── config.py
        │   ├── db.py
        │   ├── unit_of_work.py
        │   ├── event_bus.py
        │   ├── outbox.py
        │   ├── idempotency.py
        │   └── security.py
        └── observability/
            ├── logging.py
            ├── tracing.py
            └── redaction.py

src/financia_mcp/
├── server.py
├── client.py
├── auth.py
├── cli.py
├── config.py
└── tools/
    ├── registrar_gasto.py
    ├── consultar_saldo_rubro.py
    ├── listar_gastos.py
    ├── generar_informe.py
    └── buscar_normativa.py

web/
├── index.html
├── package.json
├── vite.config.js
└── src/
    ├── main.jsx
    ├── App.jsx
    ├── api/client.js
    ├── components/
    ├── features/
    │   ├── donantes/
    │   ├── convenios/
    │   ├── gastos/
    │   ├── informes/
    │   ├── normativa/
    │   └── auditoria/
    └── tests/

tests/
├── unit/
├── integration/
├── contract/
├── bdd/
├── isolation/
├── concurrency/
├── resilience/
└── fixtures/

scripts/
├── load/
│   ├── nfr01_api.js
│   ├── nfr02_asistente.js
│   └── nfr04_throughput.js
├── concurrency/
│   └── nfr11_confirmaciones.js
├── extraction/
│   ├── nfr03_extraccion.py
│   └── nfr08_exactitud.py
├── rag/
│   └── nfr09_fundamentacion.py
├── monitor/
│   └── nfr05_disponibilidad.py
├── backup/
│   └── nfr07_restauracion.py
├── resilience/
│   └── nfr06_llm.py
├── security/
│   └── nfr10_aislamiento.py
├── seed/
│   └── seed_demo.py
└── dev/
    └── verificar.ps1

migrations/
├── env.py
└── versions/

infra/
├── docker-compose.yml
├── postgres/
│   └── init.sql
├── Dockerfile.api
├── Dockerfile.mcp
└── Dockerfile.web

.env.example
.importlinter
alembic.ini
pyproject.toml
```

**Structure Decision**: se materializa la estructura ya cerrada para el
Entregable 2: un monolito modular por bounded context en
`src/financia/contexts/<contexto>/{domain,application,infrastructure}`, una capa
HTTP en `src/financia/api`, utilidades transversales en `src/financia/shared`,
el servidor MCP en `src/financia_mcp/` y la SPA en `web/`. No se usa la
estructura de plantilla `backend/frontend` ni se crean servicios por contexto.
Las tablas de cada contexto viven en su propio esquema PostgreSQL y las
referencias cruzadas son por ID, sin FK entre contextos, para preservar E2-03.

## Phase 0: Outline & Research

Phase 0 no deja incógnitas: todas las decisiones de tecnología ya están
cerradas por la misión y por el Entregable 1. `research.md` consolida las
decisiones, alternativas y su justificación. Las decisiones de arquitectura
AD-01..AD-06 se resumen aquí y se detallan en `docs/e2/DECISIONES.md`.

### AD-01 — Monolito modular frente a microservicios

- **Alternativas consideradas**:
  1. Microservicios por bounded context (6 servicios, API gateway, broker y
     bases separadas).
  2. Monolito modular con un solo despliegue de API y un proceso MCP.
  3. Funciones serverless por caso de uso.
- **Decisión**: monolito modular. La API y el servidor MCP son procesos
  separados; los seis contextos comparten un PostgreSQL y se comunican por
  puertos, contratos publicados y eventos en proceso. Las fronteras se
  verifican con `import-linter` y pruebas de arquitectura.
- **Consecuencias**:
  - Positivas: una sola transacción ACID para confirmar el Gasto y descontar el
    Saldo disponible; menos latencia de red; una sola base que respaldar;
    operación simple para 50 ESAL.
  - Negativas: no hay escalado independiente por contexto y existe riesgo de
    acoplamiento. Mitigación: módulos con dependencias explícitas, contratos
    versionados, eventos y prohibición de importar `domain`/`application` de
    otro contexto.
- **NFR que habilita**: NFR-01, NFR-04, NFR-05, NFR-07, NFR-11.

### AD-02 — Gemini 2.5 Flash frente a GPT-4o-mini, Llama autoalojado y Claude

- **Alternativas consideradas**:
  1. GPT-4o-mini: buena relación costo/latencia, pero otro proveedor y otra
     cuota.
  2. Llama 3.x autoalojado: control y costo marginal bajo a escala, pero exige
     GPU, MLOps y tiempo de arranque; inviable para el piloto.
  3. Claude 3.5/4 Sonnet: buena calidad, mayor costo por token y latencia.
  4. Gemini 2.5 Flash: multimodal PDF/JPG/PNG, latencia y costo adecuados para
     el piloto, disponible en Google AI Studio.
- **Decisión**: Gemini 2.5 Flash mediante `google-genai`, modelo configurable
  por `LLM_MODEL` (por defecto `gemini-3.5-flash-lite`), siempre detrás del puerto
  `LLMProvider`. El adaptador simulado se usa en pruebas y en demostración
  local (`LLM_PROVIDER=simulado`); **no** es un fallback de producción.
- **Consecuencias**:
  - Positivas: extracción multimodal sin OCR propio; menor costo operativo;
    el puerto permite cambiar de proveedor sin tocar dominio ni aplicación.
  - Negativas: dependencia de un proveedor externo, cuotas y residencia de
    datos. Mitigación: contrato `LLMProvider`, prompts versionados, adaptador
    simulado, revisión de términos y degradación a registro manual.
- **NFR que habilita**: NFR-02, NFR-03, NFR-06, NFR-08, NFR-09.

### AD-03 — Eventos de dominio en proceso frente a broker

- **Alternativas consideradas**:
  1. Broker externo (Kafka o RabbitMQ) con eventos durables.
  2. Llamadas síncronas entre contextos.
  3. Bus de eventos en proceso con patrón outbox en PostgreSQL.
- **Decisión**: eventos de dominio en proceso con outbox transaccional en
  PostgreSQL. `GastoConfirmado` y `PropuestaEmitida` se escriben en
  `outbox_eventos` dentro de la misma transacción del cambio y un despachador
  los publica a consumidores idempotentes. No hay broker externo.
- **Consecuencias**:
  - Positivas: no se agrega infraestructura; los eventos sobreviven a una
    caída; la entrega es al menos una vez y los consumidores deduplican por
    `event_id`.
  - Negativas: consistencia eventual y latencia de polling (~100 ms); el orden
    solo se garantiza por agregado. Mitigación: `eventos_consumidos` y
    reintentos con backoff.
- **NFR que habilita**: NFR-01, NFR-04, NFR-05, NFR-07.

### AD-04 — PostgreSQL + pgvector como único almacén frente a Postgres + Mongo + Qdrant

- **Alternativas consideradas**:
  1. PostgreSQL para transacciones, MongoDB para documentos y Qdrant para
     vectores.
  2. PostgreSQL con sistema de archivos u objeto externo para soportes y PDF.
  3. PostgreSQL 16 + pgvector como único almacén, con `bytea` y `jsonb`.
- **Decisión**: un solo PostgreSQL 16 con pgvector. Los soportes y PDF se
  guardan como `bytea` (≤ 10 MB), los campos flexibles en `jsonb`, los
  embeddings en `vector(768)` con índice HNSW y las migraciones con Alembic.
- **Consecuencias**:
  - Positivas: ACID, una sola copia de seguridad, una sola tecnología que
    operar, búsqueda vectorial suficiente para el corpus del piloto.
  - Negativas: la base crece con los soportes y el índice HNSW consume memoria.
    Mitigación: límite de 10 MB, TOAST, índice HNSW, y posibilidad futura de
    mover blobs a objeto sin cambiar el dominio.
- **NFR que habilita**: NFR-01, NFR-05, NFR-07, NFR-09, NFR-10.

### AD-05 — Tolerancia a fallos con reintentos, circuit breaker, idempotencia y fallback frente a reintento simple o cola

- **Alternativas consideradas**:
  1. Reintento simple sin circuit breaker.
  2. Cola de trabajos con reintentos y workers.
  3. Cadena de resiliencia: timeout, reintentos 1/2/4 s, circuit breaker
     5 fallos/60 s abierto 30 s, idempotencia y degradación a registro manual.
- **Decisión**: cadena de resiliencia en el adaptador del proveedor LLM. La
  extracción es asíncrona: la API responde en ≤ 1.000 ms con el Gasto
  Propuesto y el aviso de extracción en proceso; los reintentos ocurren fuera
  del request. Si el circuito está abierto o se agotan los reintentos, el
  Gasto queda Propuesto y se habilita el registro manual. El estado
  `estadoExtraccion = NoDisponible` se expone en `GET /gastos/{gastoId}` y la UI lo
  consulta cada 1 s, de modo que el aviso se muestra en ≤ 1.000 ms desde que
  cambia el estado. El adaptador simulado nunca sustituye datos reales en
  producción. Las mutaciones aceptan `Idempotency-Key` y se deduplican por
  organización.
- **Consecuencias**:
  - Positivas: el usuario no espera 12 s para saber que el proveedor falló; no
    se generan datos falsos; los reintentos del cliente no duplican gastos.
  - Negativas: el estado del circuit breaker es local al proceso; con varias
    instancias se necesita un almacén compartido. Mitigación: una instancia en
    el piloto y migración futura a un breaker compartido.
- **NFR que habilita**: NFR-02, NFR-03, NFR-04, NFR-06, NFR-08, NFR-11.

### AD-06 — Bloqueo optimista frente a SELECT FOR UPDATE y lock distribuido

- **Alternativas consideradas**:
  1. `SELECT ... FOR UPDATE` sobre `convenios` y `rubros`.
  2. Lock distribuido con Redis/Redlock.
  3. Bloqueo optimista con columna `version` en `Convenio`.
- **Decisión**: bloqueo optimista. La confirmación lee el Convenio y sus Rubros,
  valida INV-CON-02/03/04, actualiza `rubros.ejecutado`, incrementa
  `convenios.version` con `WHERE id = :id AND version = :version`, inserta el
  Gasto Confirmado, la auditoría y el evento en la misma transacción. Si la
  actualización afecta 0 filas, reintenta hasta 3 veces con backoff 10/20/40 ms
  y, si persiste, devuelve 409 `CONFLICTO_CONCURRENCIA`. La restricción
  `ejecutado <= tope` en la base es la última línea de defensa.
- **Consecuencias**:
  - Positivas: no se retienen locks largos; buen throughput; 0
    sobre-ejecuciones incluso con 50 confirmaciones simultáneas; no se agrega
    Redis.
  - Negativas: bajo contención puede haber conflictos y reintentos; algunos
    clientes recibirán 409 y deberán reintentar. Mitigación: reintento acotado,
    backoff y respuesta Problem Details clara.
- **NFR que habilita**: NFR-01, NFR-04, NFR-05, NFR-11.

### Research consolidado

`research.md` documenta además: aislamiento multi-tenant con `organizacion_id`
y RLS, manejo de dinero con `Decimal`, algoritmo del dígito de verificación
módulo 11, estrategia de embeddings (768 dimensiones, coseno, umbral estricto
> 0,75), generación de PDF con ReportLab, autenticación JWT con scopes,
idempotencia, observabilidad y estrategia de pruebas. No queda ninguna
incógnita pendiente.

## Phase 1: Design & Contracts

**Prerequisites**: `research.md` completo.

### Data model

`data-model.md` contiene el modelo físico completo: tablas por contexto,
columnas, tipos, claves primarias y foráneas, índices, restricciones `CHECK`,
reglas de inmutabilidad y el diagrama ER en Mermaid. Las decisiones clave son:

- `rubros.ejecutado <= rubros.tope` como restricción de base (INV-CON-02).
- `gastos.estado` con `CHECK` y transiciones Propuesto → Confirmado → Anulado.
- `gastos.motivo_anulacion` obligatorio cuando `estado = 'Anulado'`.
- `soportes.content_type` restringido a PDF/JPEG/PNG y
  `soportes.tamano_bytes <= 10.485.760`.
- `propuesta_campos.confianza` entre 0 y 1.
- `consultas_normativas.umbral_relevancia = 0.750` y coherencia
  `Fundamentada` ⇔ `mejor_puntaje > 0.750`.
- `citas.puntaje > 0.750` y versión del documento copiada en la cita.
- `informes_ejecucion.total = Σ lineas_informe.valor` verificado por dominio y
  prueba; informe Emitido inmutable.
- `registros_auditoria` de solo anexado, sin contenido de documentos ni datos
  personales en logs.

### Contracts

- `contracts/openapi.yaml`: OpenAPI 3.1 válido con todos los endpoints de
  negocio, esquemas de entrada/salida, seguridad bearer y Problem Details.
- `contracts/mcp-tools.md`: exactamente cinco herramientas
  (`registrar_gasto`, `consultar_saldo_rubro`, `listar_gastos`,
  `generar_informe`, `buscar_normativa`) con entrada, salida, errores y
  permisos.
- `contracts/eventos.md`: `GastoConfirmado` y `PropuestaEmitida` con sobre,
  payload, semántica de entrega, idempotencia y consumidores.

### Quickstart

`quickstart.md` describe el recorrido de demostración de 10 pasos, con comandos
reproducibles y resultados esperados, desde el arranque del stack hasta la
verificación de las 5 herramientas MCP y del rechazo de confirmación por el
agente.

### Trazabilidad RF/NFR → capa → endpoint o herramienta → prueba prevista

| RF/NFR | Capa | Endpoint o herramienta | Prueba prevista |
| :--- | :--- | :--- | :--- |
| RF-01 | Dominio GestionFondos + API | `POST /donantes` | `tests/integration/test_rf01_donantes.py` |
| RF-02 | Dominio GestionFondos + API | `POST /convenios` | `tests/integration/test_rf02_convenios.py` |
| RF-03 | Dominio/Aplicación EjecucionGastos + API | `POST /gastos` (multipart) | `tests/integration/test_rf03_soportes.py` |
| RF-04 | Aplicación AsistenciaIA + `LLMProvider` | `POST /gastos/{gastoId}/extraccion`; `GET /gastos/{gastoId}` | `tests/integration/test_rf04_extraccion.py` |
| RF-05 | Aplicación AsistenciaIA/GestionFondos | `GET /convenios/{convenioId}/rubros/{rubroId}/saldo`; propuesta en `GET /gastos/{gastoId}` | `tests/integration/test_rf05_imputacion.py` |
| RF-06 | Dominio/Aplicación EjecucionGastos + API | `POST /gastos/{gastoId}/confirmacion` | `tests/integration/test_rf06_confirmacion.py` |
| RF-07 | Dominio GestionFondos/EjecucionGastos + API | `POST /gastos/{gastoId}/confirmacion` (errores) | `tests/integration/test_rf07_invariantes.py` |
| RF-08 | Dominio/Aplicación AsesoriaNormativa + API | `POST /consultas-normativas` | `tests/integration/test_rf08_rag.py` |
| RF-09 | Dominio AsesoriaNormativa + API | `POST /consultas-normativas` (SinFundamento) | `tests/integration/test_rf09_sinfundamento.py` |
| RF-10 | Infraestructura AsesoriaNormativa + API | `POST /consultas-normativas`; `GET /consultas-normativas/{consultaId}` | `tests/integration/test_rf10_versionado.py` |
| RF-11 | Dominio/Aplicación RendicionCuentas + API | `POST /informes`; `GET /informes/{informeId}/pdf` | `tests/integration/test_rf11_informes.py` |
| RF-12 | Servidor MCP + API | `registrar_gasto`, `consultar_saldo_rubro`, `listar_gastos`, `generar_informe`, `buscar_normativa` | `tests/contract/test_mcp_tools.py` |
| RF-13 | Dominio/Infra IdentidadAuditoria + API | `GET /auditoria` | `tests/integration/test_rf13_auditoria.py` |
| RF-14 | Dominio/Aplicación EjecucionGastos + API | `POST /gastos/{gastoId}/anulacion` | `tests/integration/test_rf14_anulacion.py` |
| RF-15 | Dominio GestionFondos/EjecucionGastos + API | `POST /convenios`; `POST /gastos/{gastoId}/confirmacion` | `tests/integration/test_rf15_limite_admin.py` |
| NFR-01 | API + PostgreSQL | Endpoints de lectura y confirmación | `scripts/load/nfr01_api.js` + `evidence/e2/` |
| NFR-02 | AsistenciaIA/AsesoriaNormativa | `POST /consultas-normativas` | `scripts/load/nfr02_asistente.js` + `evidence/e2/` |
| NFR-03 | AsistenciaIA + `LLMProvider` | `POST /gastos` + extracción | `scripts/extraction/nfr03_extraccion.py` + `evidence/e2/` |
| NFR-04 | API + MCP | Carga combinada API 20 RPS + asistente 2 RPS | `scripts/load/nfr04_throughput.js` + `evidence/e2/` |
| NFR-05 | Infra API/MCP/PostgreSQL | `GET /salud`, `GET /listo` + monitor sintético | `scripts/monitor/nfr05_disponibilidad.py` + `evidence/e2/` |
| NFR-06 | Infra `LLMProvider` | `POST /gastos/{gastoId}/extraccion` con proveedor 503 | `scripts/resilience/nfr06_llm.py` + `evidence/e2/` |
| NFR-07 | Infra PostgreSQL | Respaldo y restauración | `scripts/backup/nfr07_restauracion.py` + `evidence/e2/` |
| NFR-08 | AsistenciaIA + `LLMProvider` | Extracción sobre 50 soportes etiquetados | `scripts/extraction/nfr08_exactitud.py` + `evidence/e2/` |
| NFR-09 | AsesoriaNormativa + pgvector | `POST /consultas-normativas` sobre 30 + 10 preguntas | `scripts/rag/nfr09_fundamentacion.py` + `evidence/e2/` |
| NFR-10 | API/MCP/PostgreSQL | Todos los endpoints con `organizacion_id` | `scripts/security/nfr10_aislamiento.py` + `evidence/e2/` |
| NFR-11 | Dominio/PostgreSQL | `POST /gastos/{gastoId}/confirmacion` concurrente | `scripts/concurrency/nfr11_confirmaciones.js` + `evidence/e2/` |

**Cobertura**: 15/15 RF y 11/11 NFR aparecen al menos una vez en la tabla.

### Re-evaluación de la Constitución (post-diseño)

Tras generar `data-model.md`, `contracts/` y `quickstart.md`, se repiten los
11 gates: todos permanecen en PASS. Los contratos preceden al código (E2-02),
las fronteras están reflejadas en la estructura y en el modelo de datos
(E2-03), las pruebas están planificadas por RF/NFR (E2-04) y cada NFR tiene
script de medición (E2-05). No hay violaciones que justificar.

## Phase 2: Task Planning Approach

`/speckit.tasks` genera `tasks.md` organizado por historia de usuario, con
tareas de prueba primero (la constitución E2-04 las hace obligatorias), luego
modelo, servicio, endpoint y UI. La estrategia es MVP incremental:

1. **Fundacional**: estructura, configuración, base de datos, auth, errores,
   logging, outbox, idempotencia, auditoría y fixtures.
2. **US1 (P1)**: Donante y Convenio con Rubros y Topes (RF-01, RF-02, RF-15).
3. **US2 (P1)**: Soporte, extracción y propuesta (RF-03, RF-04, RF-05).
4. **US3 (P1)**: Confirmación con invariantes y concurrencia (RF-06, RF-07,
   RF-15, NFR-11).
5. **US4 (P1)**: Auditoría de solo anexado (RF-13).
6. **US5 (P2)**: RAG normativo con citas y SinFundamento (RF-08, RF-09,
   RF-10).
7. **US6 (P2)**: Informe de ejecución PDF (RF-11).
8. **US7 (P2)**: Servidor MCP con las 5 herramientas (RF-12).
9. **US8 (P3)**: Anulación de Gasto (RF-14).
10. **Polish**: NFR-01..NFR-11, seguridad, documentación, quickstart y
    evidencia.

Cada tarea incluye ruta exacta y cita el RF/NFR y, cuando aplica, el campo
restringido de `data-model.md`.

## Complexity Tracking

No hay violaciones de la constitución que justificar. La única complejidad
adicional es la separación en dos procesos (API y MCP) y una SPA; se acepta
porque la constitución E2-03 exige que el agente acceda solo por MCP. El
`SELECT FOR UPDATE` y el lock distribuido se descartaron en AD-06 por
simplicidad operativa; el outbox se prefiere al broker en AD-03 por la misma
razón.

## Risks & Mitigations

| Riesgo | Impacto | Mitigación |
| :--- | :--- | :--- |
| Cuota o latencia variable de Gemini 2.5 Flash | NFR-02, NFR-03, NFR-06 | Timeout, reintentos 1/2/4 s, circuit breaker, extracción asíncrona y registro manual; adaptador simulado solo para pruebas. |
| Contención del bloqueo optimista con 50 confirmaciones | NFR-11, NFR-04 | Reintento acotado con backoff, `CHECK ejecutado <= tope`, respuesta 409 clara y prueba k6 dedicada. |
| Crecimiento de la base por soportes de 10 MB | NFR-05, NFR-07 | Límite duro, TOAST, política de retención y migración futura a objeto externo sin cambiar el dominio. |
| Fugas entre organizaciones | NFR-10 | `organizacion_id` obligatorio, filtros por repositorio, RLS y suite de 100 pruebas de aislamiento. |
| Deriva del umbral RAG 0,75 | RF-09, NFR-09 | Constante de dominio y `CHECK umbral_relevancia = 0.750`; prueba del borde exacto 0,75. |
| Eventos perdidos o duplicados | RF-13, RF-11 | Outbox transaccional, entrega al menos una vez y deduplicación por `event_id`. |
| PDF o soporte con datos personales en logs | NFR-10 | Redacción en logging; se registran IDs, hashes y tamaños, nunca contenido. |
