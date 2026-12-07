# Tasks: Prototipo funcional de FinancIA (Entregable 2)

**Input**: Design documents from `/specs/007-prototipo-financia/`

**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`,
`contracts/openapi.yaml`, `contracts/mcp-tools.md`, `contracts/eventos.md`,
`quickstart.md`.

**Tests**: obligatorias por la constitución E2-04. Cada tarea de prueba declara
el RF/NFR que verifica. Las pruebas se escriben antes de la implementación y
deben fallar primero.

**Organization**: tareas agrupadas por historia de usuario para permitir
implementación y prueba independientes. La estrategia es MVP incremental:
Fundacional → US1 → US2 → US3 → US4 → US5 → US6 → US7 → US8 → Polish.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: puede ejecutarse en paralelo (archivos distintos, sin dependencia de
  una tarea incompleta).
- **[Story]**: US1..US8 para tareas de historia; ausente en Setup, Foundational
  y Polish.
- Cada tarea incluye una ruta exacta y cita el RF/NFR; cuando aplica, cita el
  campo restringido canónico de `data-model.md`.

## Path Conventions

- Backend: `src/financia/`, `src/financia_mcp/`, `migrations/`, `tests/`.
- Frontend: `web/src/`, `web/src/tests/`.
- Scripts de NFR: `scripts/`.
- Infraestructura: `infra/`.
- Evidencia: `evidence/e2/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: inicializar el repositorio, dependencias, contenedores y
herramientas de calidad.

- [ ] T001 Crear la estructura de carpetas de `src/financia/`, `src/financia_mcp/`, `web/`, `tests/`, `scripts/`, `migrations/` e `infra/` según `plan.md`, y actualizar `pyproject.toml` con FastAPI, SQLAlchemy 2 async, asyncpg, Alembic, Pydantic 2, pydantic-settings, httpx, google-genai, `mcp`, PyJWT, pgvector, ReportLab, structlog, OpenTelemetry, pytest, pytest-asyncio, pytest-bdd, Testcontainers, Ruff y mypy.
- [ ] T002 [P] Configurar Ruff, mypy, pytest, pytest-asyncio, pytest-bdd e `import-linter` en `pyproject.toml` y `.importlinter`, con reglas que prohíben importar `domain`/`application` de otro contexto (E2-03).
- [ ] T003 [P] Crear `infra/docker-compose.yml` con `postgres` (PostgreSQL 16 + pgvector), `api`, `mcp` y `web`, healthchecks y volúmenes; crear `infra/postgres/init.sql` con `CREATE EXTENSION IF NOT EXISTS vector;`.
- [ ] T004 [P] Crear `.env.example` con `DATABASE_URL`, `JWT_SECRET`, `JWT_ALGORITHM`, `LLM_PROVIDER`, `LLM_MODEL`, `GOOGLE_API_KEY`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS`, `API_BASE_URL`, `LOG_LEVEL` y `ENVIRONMENT`, sin secretos reales; verificar que `.env` está en `.gitignore`.
- [ ] T005 [P] Crear `alembic.ini`, `migrations/env.py` y `migrations/versions/` con configuración async y carga de `DATABASE_URL` desde el entorno.
- [ ] T006 [P] Crear la SPA `web/` con Vite, React 18, React Router 6 y TanStack Query; `web/package.json`, `web/vite.config.js`, `web/index.html` y `web/src/main.jsx`.
- [ ] T007 [P] Crear el esqueleto del servidor MCP en `src/financia_mcp/server.py`, `src/financia_mcp/config.py`, `src/financia_mcp/auth.py` y `src/financia_mcp/client.py`, sin acceso a base de datos (E2-03).
- [ ] T008 [P] Configurar logging JSON en `src/financia/shared/observability/logging.py` y trazabilidad en `tracing.py`, con `request_id` y `trace_id`, y redacción de PII/contenido en `redaction.py`.
- [ ] T009 [P] Configurar fixtures de prueba en `tests/conftest.py` y `tests/fixtures/` con PostgreSQL Testcontainers, migraciones, organización demo y tokens de tesorero, director y agente.
- [ ] T010 [P] Crear `scripts/seed/seed_demo.py` para sembrar organización, usuarios, tokens de demo y datos base; crear `scripts/dev/verificar.ps1` con los comandos de verificación local.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: infraestructura que debe existir antes de cualquier historia.

**⚠️ CRITICAL**: ninguna historia puede comenzar hasta completar esta fase.

- [ ] T011 Implementar el shared kernel en `src/financia/shared/domain/`: `ids.py` (UUID), `dinero.py` (`Decimal`, 2 posiciones, no negativo), `errors.py` (errores de dominio y códigos) y `clock.py` (UTC).
- [ ] T012 [P] Implementar `src/financia/shared/infrastructure/config.py` con pydantic-settings y validación de variables; prohibir valores por defecto de secretos.
- [ ] T013 Implementar `src/financia/shared/infrastructure/db.py` y `unit_of_work.py` con `AsyncSession`, transacciones, `SET LOCAL app.organizacion_id` y cierre seguro.
- [ ] T014 Definir el helper y las políticas RLS multi-tenant por tabla en `migrations/helpers/rls.py` para que T024 las aplique; documentar el rol de sistema que omite RLS en migraciones/seed (NFR-10).
- [ ] T015 Implementar `src/financia/api/errors.py` con el manejador Problem Details RFC 9457: `type`, `title`, `status`, `detail`, `instance`, `codigo`, `request_id`, `trace_id` y `errors`; mapear los cinco códigos de negocio.
- [ ] T016 Implementar `src/financia/shared/infrastructure/security.py` con JWT, claims `sub`, `org`, `rol` y `scope`, y dependencias de autorización para `gastos:propose`, `gastos:write`, `gastos:read`, `fondos:read`, `informes:generate` y `normativa:read`.
- [ ] T017 Implementar el servicio de idempotencia en `src/financia/shared/infrastructure/idempotency.py` con UK `(organizacion_id, clave)`, hash del request, respuesta almacenada y expiración de 24 h; la tabla `shared.idempotency_keys` se crea en la migración inicial T024 (data-model.md: `idempotency_keys.clave`).
- [ ] T018 Implementar el outbox y bus en proceso en `src/financia/shared/infrastructure/outbox.py` y `event_bus.py`, con `event_type` en `GastoConfirmado`/`PropuestaEmitida` y deduplicación por `(consumer, eventId)`; las tablas `shared.outbox_eventos` y `shared.eventos_consumidos` se crean en la migración inicial T024 (data-model.md: `outbox_eventos.event_type`).
- [ ] T019 Implementar `src/financia/contexts/identidad_auditoria/domain/registro_auditoria.py` y su trigger de solo anexado en `infrastructure/append_only.py`; registrar `accion`, `entidad`, `entidadId`, `cambios`, `requestId` y `traceId`; la tabla `identidad.registros_auditoria` se crea en la migración inicial T024 (data-model.md: `registros_auditoria.accion`).
- [ ] T020 Implementar `src/financia/api/app.py`, `middleware.py`, `deps.py` y `routers/salud.py` con `GET /salud`, `GET /listo`, CORS, correlation IDs y manejo global de errores.
- [ ] T021 [P] Crear la prueba de contrato base `tests/contract/test_openapi_contract.py` que carga `contracts/openapi.yaml`, valida `yaml.safe_load` y compara rutas/estados con la app.
- [ ] T022 [P] Crear el arnés BDD `tests/bdd/conftest.py` con `pytest-bdd` y los `docs/specs/features/*.feature`; asegurar que cada escenario Must puede ejecutarse con su etiqueta `@RF-xx/@NFR-xx`.
- [ ] T023 [P] Implementar el filtro de logs y la prueba `tests/integration/test_logs_sin_pii.py` que verifica `request_id`, `trace_id` y ausencia de NIT, nombres, correos y contenido de soportes.
- [ ] T024 Implementar la migración inicial de las tablas de negocio y técnicas de `data-model.md` (esquemas, FK intra-contexto, índices, `CHECK`, triggers de inmutabilidad, tablas `shared.*`) y aplicar las políticas RLS definidas en T014; verificar `alembic upgrade head` sobre PostgreSQL 16 + pgvector.

**Checkpoint**: base de datos, auth, errores, idempotencia, outbox, auditoría y
fixtures listos. Las historias pueden comenzar.

---

## Phase 3: User Story 1 - Registrar Donante y Convenio con Rubros y Topes (Priority: P1) 🎯 MVP

**Goal**: constituir el Fondo restringido con Donante, Convenio, Rubros y
Topes, y dejar el Saldo disponible inicial.

**Independent Test**: registrar un Donante con NIT 900.123.456-6 y un Convenio
de COP 100.000.000,00 con rubros de COP 60.000.000,00 y COP 40.000.000,00;
verificar que cada Saldo disponible inicial es su Tope de rubro.

### Tests for User Story 1

- [ ] T025 [P] [US1] Contrato de `POST /donantes`, `GET /donantes`, `POST /convenios` y `GET /convenios/{convenioId}` en `tests/contract/test_us1_contratos.py` (RF-01, RF-02).
- [ ] T026 [P] [US1] Unitarias de `NIT` con DV módulo 11 y NIT de ejemplo 900.123.456-6 en `tests/unit/test_rf01_nit.py` (RF-01; data-model.md: `donantes.nit`).
- [ ] T027 [P] [US1] Unitarias de `Donante` y unicidad por organización en `tests/unit/test_rf01_donante.py` (RF-01, INV-DON-01; data-model.md: `donantes.nit`, `donantes.tipo_donante`).
- [ ] T028 [P] [US1] Unitarias de `Convenio`/`Rubro` para INV-CON-01 e INV-CON-04 en `tests/unit/test_rf02_convenio.py` (RF-02, RF-15; data-model.md: `convenios.monto`; data-model.md: `convenios.vigencia_inicio`; data-model.md: `convenios.vigencia_fin`; data-model.md: `convenios.porcentaje_administrativo`; data-model.md: `convenios.ejecutado_administrativo`; data-model.md: `rubros.tope`).
- [ ] T029 [P] [US1] Integración de RF-01, RF-02 y RF-15 con PostgreSQL real en `tests/integration/test_rf01_rf02_convenios.py` (RF-01, RF-02, RF-15).
- [ ] T030 [P] [US1] Aislamiento de Donante/Convenio en 100 intentos entre organizaciones en `tests/isolation/test_nfr10_donantes_convenios.py` (NFR-10).
- [ ] T031 [P] [US1] Carga NFR-01 de registro/consulta de Donante y Convenio en `scripts/load/nfr01_api.js` con umbral P95 ≤ 300 ms y P99 ≤ 800 ms a 20 RPS (NFR-01).

### Implementation for User Story 1

- [ ] T032 [P] [US1] Implementar el objeto de valor `NIT` en `src/financia/contexts/gestion_fondos/domain/nit.py` con normalización a 10 dígitos y DV módulo 11 (RF-01; data-model.md: `donantes.nit`).
- [ ] T033 [P] [US1] Implementar `Dinero` y `PeriodoVigencia` en `src/financia/contexts/gestion_fondos/domain/dinero.py` y `periodo_vigencia.py` (RF-02; data-model.md: `convenios.monto`, `convenios.vigencia_inicio`, `convenios.vigencia_fin`).
- [ ] T034 [P] [US1] Implementar el agregado `Donante` en `src/financia/contexts/gestion_fondos/domain/donante.py` (RF-01, INV-DON-01; data-model.md: `donantes.tipo_donante`).
- [ ] T035 [US1] Implementar el agregado `Convenio` y la entidad `Rubro` en `src/financia/contexts/gestion_fondos/domain/convenio.py` y `rubro.py`, con `registrar_ejecucion`, suma de topes y límite administrativo (RF-02, RF-15; data-model.md: `convenios.monto`, `convenios.porcentaje_administrativo`, `convenios.ejecutado_administrativo`, `rubros.tope`, `rubros.ejecutado`).
- [ ] T036 [US1] Implementar modelos SQLAlchemy de `fondos.donantes`, `fondos.convenios` y `fondos.rubros` en `src/financia/contexts/gestion_fondos/infrastructure/models.py` con UK, `CHECK` y `version` (RF-01, RF-02, RF-15; data-model.md: `donantes.nit`; data-model.md: `convenios.monto`; data-model.md: `convenios.version`; data-model.md: `rubros.tope`; data-model.md: `rubros.ejecutado`).
- [ ] T037 [US1] Implementar repositorios de Donante, Convenio y Rubro en `src/financia/contexts/gestion_fondos/infrastructure/repositories.py` con filtro por `organizacion_id`.
- [ ] T038 [US1] Implementar `RegistrarDonante` y `RegistrarConvenio` en `src/financia/contexts/gestion_fondos/application/` con transacción, auditoría y publicación de eventos si aplica (RF-01, RF-02).
- [ ] T039 [US1] Implementar `ConsultarSaldoRubro` en `src/financia/contexts/gestion_fondos/application/consultar_saldo_rubro.py` con `tope - ejecutado`, límite administrativo y vigencia (RF-05).
- [ ] T040 [US1] Implementar los esquemas Pydantic y routers `src/financia/api/schemas/donantes.py`, `convenios.py`, `src/financia/api/routers/donantes.py` y `convenios.py` (RF-01, RF-02, RF-05).
- [ ] T041 [US1] Implementar las pantallas `web/src/features/donantes/` y `web/src/features/convenios/` con formularios, lista de Rubros y Saldo disponible.
- [ ] T042 [US1] Ejecutar las pruebas de US1 y guardar la salida real en `evidence/e2/us1.md`; verificar NIT duplicado 409, suma de topes 100.000.000,01 rechazada y límite administrativo 10 % por defecto.

**Checkpoint**: US1 funcional e independiente; el Saldo inicial de cada Rubro es
su Tope.

---

## Phase 4: User Story 2 - Cargar Soporte y obtener Propuesta de extracción e imputación (Priority: P1)

**Goal**: convertir un Soporte PDF/JPG/PNG en un Gasto Propuesto y una
PropuestaExtraccion inmutable con Confianza por campo, sin ejecutar saldo.

**Independent Test**: cargar un PDF de 2 MB y verificar Gasto `Propuesto` +
PropuestaExtraccion con cinco campos y Confianza entre 0 y 1; el Saldo no
cambia.

### Tests for User Story 2

- [ ] T043 [P] [US2] Contrato de `POST /gastos`, `GET /gastos/{gastoId}` y `POST /gastos/{gastoId}/extraccion` en `tests/contract/test_us2_contratos.py` (RF-03, RF-04).
- [ ] T044 [P] [US2] Unitarias de `Soporte` para formatos y tamaño en `tests/unit/test_rf03_soporte.py` (RF-03; data-model.md: `soportes.content_type`, `soportes.tamano_bytes`).
- [ ] T045 [P] [US2] Unitarias de `PropuestaExtraccion` inmutable y `Confianza` 0..1 en `tests/unit/test_rf04_propuesta.py` (RF-04, INV-PRO-01; data-model.md: `propuesta_campos.confianza`).
- [ ] T046 [P] [US2] Integración de RF-03, RF-04 y RF-05 con `LLMProvider` simulado en `tests/integration/test_rf03_rf05_extraccion.py` (RF-03, RF-04, RF-05).
- [ ] T047 [P] [US2] Resiliencia NFR-06 con proveedor 503: 3 reintentos 1/2/4 s, circuito 5 fallos/60 s abierto 30 s, aviso ≤ 1.000 ms y registro manual en `tests/resilience/test_nfr06_llm.py` y `scripts/resilience/nfr06_llm.py` (NFR-06).
- [ ] T048 [P] [US2] Arnés de exactitud NFR-08 sobre 50 soportes etiquetados en `scripts/extraction/nfr08_exactitud.py`, con ≥ 90 % de campos y ≥ 95 % en NIT y valor (NFR-08).
- [ ] T049 [P] [US2] Carga NFR-03 de extracción sobre 50 soportes en `scripts/extraction/nfr03_extraccion.py` (NFR-03).

### Implementation for User Story 2

- [ ] T050 [P] [US2] Implementar el agregado `Gasto` y el objeto de valor `Soporte` en `src/financia/contexts/ejecucion_gastos/domain/gasto.py` y `soporte.py` con estado `Propuesto` y validación de formato/tamaño (RF-03; data-model.md: `gastos.valor`; data-model.md: `gastos.fecha_soporte`; data-model.md: `gastos.estado`; data-model.md: `soportes.content_type`; data-model.md: `soportes.tamano_bytes`).
- [ ] T051 [P] [US2] Implementar `PropuestaExtraccion`, `CampoExtraido` y `Confianza` en `src/financia/contexts/asistencia_ia/domain/` con inmutabilidad y `version_prompt` (RF-04, INV-PRO-01; data-model.md: `propuesta_campos.confianza`).
- [ ] T052 [US2] Definir el puerto `LLMProvider` en `src/financia/contexts/asistencia_ia/application/ports.py` con extracción estructurada y salida por campo.
- [ ] T053 [P] [US2] Implementar `GeminiProvider` en `src/financia/contexts/asistencia_ia/infrastructure/gemini_provider.py` con `google-genai`, prompt `extraccion@1.0.0` y JSON validado por Pydantic.
- [ ] T054 [P] [US2] Implementar `SimulatedProvider` en `src/financia/contexts/asistencia_ia/infrastructure/simulated_provider.py` para pruebas y demo local, sin uso como fallback de producción.
- [ ] T055 [US2] Implementar `ResilientProvider` y `CircuitBreaker` en `src/financia/contexts/asistencia_ia/infrastructure/` con timeout, reintentos 1/2/4 s y circuito 5 fallos/60 s abierto 30 s (NFR-06).
- [ ] T056 [US2] Implementar modelos de `ejecucion.gastos` y `ejecucion.soportes` en `src/financia/contexts/ejecucion_gastos/infrastructure/models.py` con `CHECK` de estado, formato y tamaño (RF-03, INV-GAS-01; data-model.md: `gastos.estado`, `soportes.content_type`, `soportes.tamano_bytes`).
- [ ] T057 [US2] Implementar modelos de `asistencia.propuestas_extraccion` y `asistencia.propuesta_campos` con triggers de inmutabilidad (RF-04, INV-PRO-01; data-model.md: `propuesta_campos.confianza`).
- [ ] T058 [US2] Implementar repositorios y almacenamiento `bytea` de Soportes en `src/financia/contexts/ejecucion_gastos/infrastructure/` con hash SHA-256 y límite de 10 MB (RF-03; data-model.md: `soportes.tamano_bytes`).
- [ ] T059 [US2] Implementar `RegistrarGasto` en `src/financia/contexts/ejecucion_gastos/application/registrar_gasto.py` con creación del Gasto Propuesto, Soporte, auditoría y encolado de extracción.
- [ ] T060 [US2] Implementar `ExtraerSoporte` y `ProponerImputacion` en `src/financia/contexts/asistencia_ia/application/` con creación de la Propuesta, `GastoConfirmado` no, `PropuestaEmitida` sí, y `saldoResultante` informativo (RF-04, RF-05; data-model.md: `propuesta_campos.confianza`).
- [ ] T061 [US2] Implementar los routers `src/financia/api/routers/gastos.py` para `POST /gastos`, `GET /gastos/{gastoId}` y `POST /gastos/{gastoId}/extraccion`, con multipart, `SOPORTE_INVALIDO` y `LLM_NO_DISPONIBLE` (RF-03, RF-04; NFR-06).
- [ ] T062 [US2] Implementar las pantallas `web/src/features/gastos/` para cargar Soporte, mostrar Confianza por campo y editar la propuesta antes de confirmar.
- [ ] T063 [US2] Ejecutar las pruebas de US2 y guardar la salida real en `evidence/e2/us2.md`; verificar que la Propuesta no cambia el Saldo y que un archivo de 10.000.001 bytes devuelve `SOPORTE_INVALIDO`.

**Checkpoint**: US2 funcional con extracción real/simulada, propuesta inmutable y
Saldo intacto.

---

## Phase 5: User Story 3 - Confirmar o corregir el Gasto con bloqueo de sobre-ejecución y fuera de vigencia (Priority: P1)

**Goal**: ejecutar el presupuesto con Confirmación humana, corrigiendo la
imputación y bloqueando sobre-ejecución, fuera de vigencia y límite
administrativo.

**Independent Test**: confirmar COP 500.000,00 contra COP 6.000.000,00 y
verificar saldo COP 5.500.000,00; luego COP 2.500.000,00 contra COP 2.100.000,00
y verificar `SOBRE_EJECUCION`.

### Tests for User Story 3

- [ ] T064 [P] [US3] Contrato de `POST /gastos/{gastoId}/confirmacion` en `tests/contract/test_us3_contratos.py` (RF-06, RF-07).
- [ ] T065 [P] [US3] Unitarias de INV-CON-02, INV-CON-03 e INV-CON-04 en `tests/unit/test_rf07_invariantes.py` (RF-07, RF-15; data-model.md: `rubros.ejecutado`; data-model.md: `rubros.tope`; data-model.md: `convenios.vigencia_inicio`; data-model.md: `convenios.vigencia_fin`; data-model.md: `convenios.porcentaje_administrativo`; data-model.md: `convenios.ejecutado_administrativo`).
- [ ] T066 [P] [US3] Integración de RF-06, RF-07 y RF-15 en `tests/integration/test_rf06_confirmacion.py` (RF-06, RF-07, RF-15).
- [ ] T067 [P] [US3] Idempotencia de Confirmación con `Idempotency-Key` en `tests/integration/test_idempotencia_confirmacion.py` (NFR-06, NFR-11; data-model.md: `idempotency_keys.clave`).
- [ ] T068 [P] [US3] Concurrencia NFR-11 con 50 confirmaciones simultáneas en `tests/concurrency/test_nfr11_confirmaciones.py` y `scripts/concurrency/nfr11_confirmaciones.js` (NFR-11; data-model.md: `convenios.version`, `rubros.ejecutado`, `rubros.tope`).
- [ ] T069 [P] [US3] Carga NFR-01/04 de Confirmación en `scripts/load/nfr01_api.js` y `scripts/load/nfr04_throughput.js`, con P95 ≤ 300 ms, P99 ≤ 800 ms a 20 RPS y 5xx ≤ 0,5 % (NFR-01, NFR-04).

### Implementation for User Story 3

- [ ] T070 [US3] Implementar `Gasto.confirmar` con validación de Soporte, Imputación, estado y fecha, y `Gasto.anular` con motivo en `src/financia/contexts/ejecucion_gastos/domain/gasto.py` (RF-06, RF-07, RF-14, INV-GAS-01, INV-GAS-02; data-model.md: `gastos.estado`; data-model.md: `gastos.fecha_soporte`; data-model.md: `gastos.motivo_anulacion`).
- [ ] T071 [US3] Implementar el servicio de dominio `Convenio.registrar_ejecucion` con INV-CON-02/03/04 y el límite administrativo en `src/financia/contexts/gestion_fondos/domain/convenio.py` (RF-07, RF-15; data-model.md: `rubros.ejecutado`; data-model.md: `rubros.tope`; data-model.md: `convenios.ejecutado_administrativo`; data-model.md: `convenios.porcentaje_administrativo`).
- [ ] T072 [US3] Implementar el bloqueo optimista en `src/financia/contexts/ejecucion_gastos/infrastructure/optimistic_lock.py` con `UPDATE ... WHERE version = :version`, 3 reintentos y backoff 10/20/40 ms (NFR-11, AD-06; data-model.md: `convenios.version`).
- [ ] T073 [US3] Implementar `ConfirmarGasto` en `src/financia/contexts/ejecucion_gastos/application/confirmar_gasto.py` con transacción única: Gasto, Rubro, Convenio, auditoría y outbox `GastoConfirmado` (RF-06, RF-07, RF-13, NFR-11; data-model.md: `gastos.estado`, `rubros.ejecutado`, `convenios.version`).
- [ ] T074 [US3] Implementar el mapeo de errores `SOBRE_EJECUCION` 409, `FUERA_DE_VIGENCIA` 422, `LIMITE_ADMINISTRATIVO` 422, `GASTO_CONFIRMADO_INMUTABLE` 409 y `CONFLICTO_CONCURRENCIA` 409 en `src/financia/api/errors.py`.
- [ ] T075 [US3] Implementar el router `POST /gastos/{gastoId}/confirmacion` con corrección opcional de `rubroId`, `valor`, `fechaSoporte`, `proveedor` y `esAdministrativo` en `src/financia/api/routers/gastos.py` (RF-06, RF-07, RF-15).
- [ ] T076 [US3] Implementar la pantalla de Confirmación/Corrección en `web/src/features/gastos/` con Saldo resultante, advertencia de Confianza y bloqueo de edición de Confirmados.
- [ ] T077 [US3] Ejecutar las pruebas de US3 y guardar la salida real en `evidence/e2/us3.md`; verificar 0 sobre-ejecuciones con 50 concurrentes, borde de vigencia exacto y borde administrativo exacto.

**Checkpoint**: US3 funcional; la Confirmación es humana, atómica y bloqueante.

---

## Phase 6: User Story 4 - Auditar quién, cuándo y qué cambió (Priority: P1)

**Goal**: bitácora de solo anexado con las acciones humanas y las propuestas del
agente.

**Independent Test**: registrar Donante, cargar Soporte, emitir Propuesta y
confirmar Gasto; consultar la bitácora y verificar las cuatro acciones; intentar
editar/borrar y recibir rechazo.

### Tests for User Story 4

- [ ] T078 [P] [US4] Contrato de `GET /auditoria` y `GET /auditoria/{registroId}` en `tests/contract/test_us4_contratos.py` (RF-13).
- [ ] T079 [P] [US4] Unitarias de solo anexado en `tests/unit/test_rf13_auditoria.py` (RF-13, INV-AUD-01; data-model.md: `registros_auditoria.accion`).
- [ ] T080 [P] [US4] Integración de RF-13 con las cuatro acciones y `actorTipo='Agente'` en `tests/integration/test_rf13_auditoria.py` (RF-13).
- [ ] T081 [P] [US4] Aislamiento de auditoría en 100 consultas entre organizaciones en `tests/isolation/test_nfr10_auditoria.py` (NFR-10).
- [ ] T082 [P] [US4] Prueba de logs JSON con `request_id`/`trace_id` y sin PII en `tests/integration/test_logs_sin_pii.py` (NFR-10).

### Implementation for User Story 4

- [ ] T083 [US4] Implementar `RegistrarAuditoria` y `ConsultarAuditoria` en `src/financia/contexts/identidad_auditoria/application/` con anexado transaccional y filtros por entidad, acción y fechas (RF-13; data-model.md: `registros_auditoria.accion`).
- [ ] T084 [US4] Implementar `src/financia/api/routers/auditoria.py` con `GET /auditoria` y `GET /auditoria/{registroId}`; asegurar 405 en `PUT`/`PATCH`/`DELETE` (RF-13, INV-AUD-01).
- [ ] T085 [US4] Implementar la pantalla `web/src/features/auditoria/` con línea de tiempo, filtros y detalle de cambios.
- [ ] T086 [US4] Ejecutar las pruebas de US4 y guardar la salida real en `evidence/e2/us4.md`; verificar que la propuesta del agente aparece con `actorTipo='Agente'` y que el intento de edición/borrado falla.

**Checkpoint**: US4 funcional; la bitácora es inmutable y consultable.

---

## Phase 7: User Story 5 - Consultar la norma con citas verificables y SinFundamento (Priority: P2)

**Goal**: RAG con citas verificables y respuesta `SinFundamento` cuando ningún
Fragmento supera 0,75.

**Independent Test**: consulta con mejor Fragmento 0,90 → Fundamentada con
Cita; consulta con mejor Fragmento 0,60 → SinFundamento sin conclusión
normativa.

### Tests for User Story 5

- [ ] T087 [P] [US5] Contrato de `POST /consultas-normativas` y `GET /consultas-normativas/{consultaId}` en `tests/contract/test_us5_contratos.py` (RF-08, RF-09, RF-10).
- [ ] T088 [P] [US5] Unitarias de umbral estricto > 0,75 y borde exacto 0,75 en `tests/unit/test_rf09_umbral.py` (RF-09, INV-NOR-01; data-model.md: `consultas_normativas.umbral_relevancia`; data-model.md: `consultas_normativas.estado_respuesta`; data-model.md: `consultas_normativas.mejor_puntaje`; data-model.md: `citas.puntaje`).
- [ ] T089 [P] [US5] Integración de RF-08, RF-09 y RF-10 con corpus versionado en `tests/integration/test_rf08_rf10_rag.py` (RF-08, RF-09, RF-10).
- [ ] T090 [P] [US5] Calidad RAG NFR-09 sobre 30 + 10 preguntas en `scripts/rag/nfr09_fundamentacion.py`, con ≥ 85 % correctas con Cita, 100 % de Fundamentadas con Cita y ≥ 90 % SinFundamento fuera del corpus (NFR-09).
- [ ] T091 [P] [US5] Carga NFR-02 del asistente a 2 RPS en `scripts/load/nfr02_asistente.js`, con P95 ≤ 6.000 ms, P99 ≤ 10.000 ms y primer token P95 ≤ 2.000 ms (NFR-02).

### Implementation for User Story 5

- [ ] T092 [P] [US5] Implementar `ConsultaNormativa`, `Cita`, `DocumentoFuente` y la regla de relevancia en `src/financia/contexts/asesoria_normativa/domain/` (RF-08, RF-09, RF-10, INV-NOR-01, INV-DOC-01; data-model.md: `consultas_normativas.estado_respuesta`; data-model.md: `consultas_normativas.umbral_relevancia`; data-model.md: `citas.puntaje`; data-model.md: `citas.version_documento`).
- [ ] T093 [US5] Implementar modelos de `normativa.documentos_fuente`, `fragmentos`, `consultas_normativas` y `citas` con `vector(768)`, índice HNSW y triggers (RF-08, RF-09, RF-10; data-model.md: `consultas_normativas.umbral_relevancia`; data-model.md: `citas.puntaje`).
- [ ] T094 [US5] Implementar `Embeddings` en `src/financia/contexts/asesoria_normativa/infrastructure/embeddings.py` con `text-embedding-004` y 768 dimensiones configurables.
- [ ] T095 [US5] Implementar `CorpusLoader` e `IndexarCorpus` en `src/financia/contexts/asesoria_normativa/infrastructure/` y `application/indexar_corpus.py` con versionado de DocumentoFuente (RF-10, INV-DOC-01).
- [ ] T096 [US5] Implementar `ResponderConsulta` en `src/financia/contexts/asesoria_normativa/application/responder_consulta.py` con recuperación coseno, `relevancia = 1 - distancia`, umbral estricto > 0,75 y al menos una Cita si es Fundamentada (RF-08, RF-09, INV-NOR-01).
- [ ] T097 [US5] Implementar `src/financia/api/routers/normativa.py` con `POST /consultas-normativas` y `GET /consultas-normativas/{consultaId}` (RF-08, RF-09, RF-10).
- [ ] T098 [US5] Implementar la pantalla `web/src/features/normativa/` con pregunta, respuesta, estado y citas verificables.
- [ ] T099 [US5] Ejecutar las pruebas de US5 y guardar la salida real en `evidence/e2/us5.md`; verificar 100 % de respuestas Fundamentadas con Cita, borde 0,75 y SinFundamento fuera del corpus.

**Checkpoint**: US5 funcional; RAG con citas y SinFundamento verificable.

---

## Phase 8: User Story 6 - Generar el Informe de ejecución por convenio en PDF (Priority: P2)

**Goal**: Informe de ejecución inmutable a una Fecha de corte, con Gastos
Confirmados, Soportes, totales y Saldos disponibles.

**Independent Test**: Convenio con tres Gastos Confirmados y un Anulado;
generar el informe y verificar que el total es la suma de líneas, el Anulado no
suma y el PDF es inmutable.

### Tests for User Story 6

- [ ] T100 [P] [US6] Contrato de `POST /informes`, `GET /informes/{informeId}` y `GET /informes/{informeId}/pdf` en `tests/contract/test_us6_contratos.py` (RF-11).
- [ ] T101 [P] [US6] Unitarias de INV-INF-01 (total = suma de líneas e inmutabilidad) en `tests/unit/test_rf11_informe.py` (RF-11; data-model.md: `informes_ejecucion.total`; data-model.md: `lineas_informe.valor`; data-model.md: `informes_ejecucion.fecha_corte`).
- [ ] T102 [P] [US6] Integración de RF-11 con Gastos Confirmados y Anulado en `tests/integration/test_rf11_informes.py` (RF-11).
- [ ] T103 [P] [US6] Carga NFR-01 de consulta de informes en `scripts/load/nfr01_api.js` (NFR-01).

### Implementation for User Story 6

- [ ] T104 [P] [US6] Implementar `InformeEjecucion`, `LineaInforme` y `SaldoInforme` en `src/financia/contexts/rendicion_cuentas/domain/` con inclusión de Confirmados con `fecha_soporte <= fecha_corte`, exclusión de Anulados, snapshots de Soporte y total exacto (RF-11, INV-INF-01; data-model.md: `informes_ejecucion.fecha_corte`; data-model.md: `informes_ejecucion.total`; data-model.md: `lineas_informe.valor`).
- [ ] T105 [US6] Implementar modelos de `rendicion.informes_ejecucion` y `lineas_informe` con triggers de inmutabilidad y trigger diferido de total (RF-11, INV-INF-01; data-model.md: `informes_ejecucion.total`).
- [ ] T106 [US6] Implementar el generador PDF `src/financia/contexts/rendicion_cuentas/infrastructure/pdf.py` con ReportLab, snapshots de Soporte (`soporteNombreArchivo`, `soporteHashSha256`), hash SHA-256 y almacenamiento `bytea` (RF-11).
- [ ] T107 [US6] Implementar `GenerarInforme` en `src/financia/contexts/rendicion_cuentas/application/generar_informe.py` con cálculo de saldos a la fecha de corte y auditoría.
- [ ] T108 [US6] Implementar `src/financia/api/routers/informes.py` con `POST /informes`, `GET /informes`, `GET /informes/{informeId}` y `GET /informes/{informeId}/pdf` (RF-11).
- [ ] T109 [US6] Implementar la pantalla `web/src/features/informes/` con selección de Convenio/Fecha de corte, totales y descarga PDF.
- [ ] T110 [US6] Ejecutar las pruebas de US6 y guardar la salida real en `evidence/e2/us6.md`; verificar que un informe emitido no se modifica y que el Anulado no suma.

**Checkpoint**: US6 funcional; el Donante recibe un PDF inmutable y exacto.

---

## Phase 9: User Story 7 - Exponer las 5 herramientas MCP con los mismos permisos e invariantes que la API (Priority: P2)

**Goal**: servidor `financia-mcp` con exactamente cinco herramientas, sin acceso
directo a la base, con los mismos permisos e invariantes que la API.

**Independent Test**: listar las 5 herramientas; confirmar por MCP una
sobre-ejecución y verificar `SOBRE_EJECUCION` y saldo intacto; verificar que el
agente no puede confirmar.

### Tests for User Story 7

- [ ] T111 [P] [US7] Contrato MCP que verifica exactamente 5 herramientas y sus esquemas en `tests/contract/test_mcp_tools.py` (RF-12).
- [ ] T112 [P] [US7] Permisos: agente `confirmar=true` → 403 y humano → confirmación con invariantes en `tests/contract/test_mcp_permisos.py` (RF-12, NFR-10).
- [ ] T113 [P] [US7] Aislamiento MCP en 100 intentos entre organizaciones en `tests/isolation/test_nfr10_mcp.py` y `scripts/security/nfr10_aislamiento.py` (NFR-10).
- [ ] T114 [P] [US7] Integración de las 5 herramientas contra la API real en `tests/contract/test_mcp_integracion.py` (RF-12).

### Implementation for User Story 7

- [ ] T115 [US7] Implementar `src/financia_mcp/server.py` con `list_tools` que devuelve exactamente `registrar_gasto`, `consultar_saldo_rubro`, `listar_gastos`, `generar_informe` y `buscar_normativa`; sin herramienta de confirmación directa (RF-12).
- [ ] T116 [US7] Implementar `src/financia_mcp/client.py` y `auth.py` para llamar a la API con el token del cliente, propagar `Idempotency-Key` y devolver Problem Details sin reformular (RF-12, NFR-10).
- [ ] T117 [P] [US7] Implementar `src/financia_mcp/tools/registrar_gasto.py` con `confirmar=false` para el agente y `confirmar=true` solo con `gastos:write` (RF-03, RF-06, RF-12).
- [ ] T118 [P] [US7] Implementar `src/financia_mcp/tools/consultar_saldo_rubro.py` (RF-05, RF-12).
- [ ] T119 [P] [US7] Implementar `src/financia_mcp/tools/listar_gastos.py` con filtros y paginación (RF-12).
- [ ] T120 [P] [US7] Implementar `src/financia_mcp/tools/generar_informe.py` (RF-11, RF-12).
- [ ] T121 [P] [US7] Implementar `src/financia_mcp/tools/buscar_normativa.py` (RF-08, RF-09, RF-12).
- [ ] T122 [US7] Implementar `src/financia_mcp/cli.py` para `list-tools` y `call` usados en `quickstart.md`.
- [ ] T123 [US7] Ejecutar las pruebas de US7 y guardar la salida real en `evidence/e2/us7.md`; verificar 5 herramientas, 0 fugas entre organizaciones y que el agente no confirma.

**Checkpoint**: US7 funcional; el agente opera solo por MCP y no escribe en la
base.

---

## Phase 10: User Story 8 - Anular un Gasto confirmado con motivo y liberar saldo (Priority: P3)

**Goal**: anular un Gasto Confirmado con motivo, liberar Saldo disponible y
conservar la trazabilidad.

**Independent Test**: anular un Gasto Confirmado de COP 500.000,00 que dejó el
saldo en COP 5.500.000,00; verificar que vuelve a COP 6.000.000,00 y que editar
el Gasto se rechaza.

### Tests for User Story 8

- [ ] T124 [P] [US8] Contrato de `POST /gastos/{gastoId}/anulacion` en `tests/contract/test_us8_contratos.py` (RF-14).
- [ ] T125 [P] [US8] Unitarias de INV-GAS-02 y motivo obligatorio en `tests/unit/test_rf14_anulacion.py` (RF-14, INV-GAS-02; data-model.md: `gastos.motivo_anulacion`, `gastos.estado`).
- [ ] T126 [P] [US8] Integración de RF-14 y liberación de saldo en `tests/integration/test_rf14_anulacion.py` (RF-14).
- [ ] T127 [P] [US8] Carga NFR-01 de anulación en `scripts/load/nfr01_api.js` (NFR-01).

### Implementation for User Story 8

- [ ] T128 [US8] Implementar `AnularGasto` en `src/financia/contexts/ejecucion_gastos/application/anular_gasto.py` con transacción única, bloqueo optimista de `convenios.version`, liberación de `rubros.ejecutado`, ajuste de `convenios.ejecutado_administrativo` si aplica y auditoría (RF-14, INV-GAS-02; data-model.md: `gastos.motivo_anulacion`; data-model.md: `rubros.ejecutado`; data-model.md: `convenios.version`).
- [ ] T129 [US8] Implementar el router `POST /gastos/{gastoId}/anulacion` en `src/financia/api/routers/gastos.py` (RF-14).
- [ ] T130 [US8] Implementar la acción de anulación en `web/src/features/gastos/` con motivo obligatorio y confirmación.
- [ ] T131 [US8] Ejecutar las pruebas de US8 y guardar la salida real en `evidence/e2/us8.md`; verificar que el saldo se restituye y que el Gasto Anulado no suma en el informe.

**Checkpoint**: US8 funcional; la única reversión es la anulación con motivo.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: NFR, seguridad, documentación, quickstart y evidencia final.

- [ ] T132 [P] Implementar `scripts/monitor/nfr05_disponibilidad.py` con monitor sintético cada 60 s y cálculo de disponibilidad ≥ 99,5 % (NFR-05).
- [ ] T133 [P] Implementar `scripts/backup/nfr07_restauracion.py` con respaldo, restauración y medición de RPO ≤ 24 h y RTO ≤ 4 h (NFR-07).
- [ ] T134 [P] Configurar TLS ≥ 1.2 y AES-256 en reposo en `infra/` y documentar la configuración en `evidence/e2/nfr10-seguridad.md` (NFR-10).
- [ ] T135 [P] Ejecutar y guardar la evidencia final de NFR-01 y NFR-04 en `evidence/e2/nfr01-nfr04-carga.md` (NFR-01, NFR-04).
- [ ] T136 [P] Ejecutar y guardar la evidencia final de NFR-03 y NFR-08 en `evidence/e2/nfr03-nfr08-extraccion.md` (NFR-03, NFR-08).
- [ ] T137 [P] Ejecutar y guardar la evidencia final de NFR-02 y NFR-09 en `evidence/e2/nfr02-nfr09-rag.md` (NFR-02, NFR-09).
- [ ] T138 [P] Ejecutar y guardar la evidencia final de NFR-11 en `evidence/e2/nfr11-concurrencia.md` (NFR-11).
- [ ] T139 [P] Ejecutar la suite de aislamiento NFR-10 (API + MCP) con `scripts/security/nfr10_aislamiento.py` y guardar `evidence/e2/nfr10-aislamiento.md` (NFR-10).
- [ ] T140 [P] Ejecutar la suite de resiliencia NFR-06 con `scripts/resilience/nfr06_llm.py` y guardar `evidence/e2/nfr06-resiliencia.md` (NFR-06).
- [ ] T141 Validar el recorrido de 10 pasos de `quickstart.md` y guardar la salida real en `evidence/e2/quickstart-10-pasos.md`.
- [ ] T142 Validar `contracts/openapi.yaml` con `yaml.safe_load`, validar los esquemas MCP y ejecutar las pruebas de contrato; guardar la salida en `evidence/e2/contratos.md` (E2-02).
- [ ] T143 Ejecutar `rtm-audit` sin `--write` y confirmar 0 errores; verificar que `docs/specs/sdd/*.yaml` y `docs/specs/features/*.feature` no cambiaron (constitución V).
- [ ] T144 Verificar la tabla de trazabilidad de `plan.md`: 15/15 RF y 11/11 NFR con al menos una fila; guardar la salida en `evidence/e2/trazabilidad.md` (E2-04).
- [ ] T145 Actualizar `docs/specs/prompt-logbook-2.md` con la sesión PL-02 y guardar la evidencia de revisión humana en `evidence/e2/pl-02-plan.md` (E2-01).
- [ ] T146 Ejecutar la revisión final de seguridad: sin secretos en el repo, `.env` ignorado, logs sin PII, permisos de auditoría y scopes MCP (NFR-10).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sin dependencias; puede comenzar de inmediato.
- **Foundational (Phase 2)**: depende de Setup y **bloquea** todas las
  historias.
- **US1 (Phase 3)**: depende de Foundational; es el MVP.
- **US2 (Phase 4)**: depende de Foundational y de US1 para el Convenio/Rubro.
- **US3 (Phase 5)**: depende de US1 y US2 (Gasto Propuesto y Convenio).
- **US4 (Phase 6)**: depende de Foundational y US1/US2/US3 para las acciones
  auditables.
- **US5 (Phase 7)**: depende de Foundational; puede ir en paralelo con US3/US4
  si hay capacidad, porque su corpus es independiente.
- **US6 (Phase 8)**: depende de US1, US2, US3 y US4 (Gastos Confirmados,
  auditoría).
- **US7 (Phase 9)**: depende de US1..US6 para exponer las 5 herramientas.
- **US8 (Phase 10)**: depende de US3 (Gasto Confirmado) y US6 (informe que
  excluye Anulados).
- **Polish (Phase 11)**: depende de todas las historias.

### Within Each User Story

- Las pruebas se escriben primero y deben fallar antes de la implementación.
- Modelos/dominio antes de repositorios; repositorios antes de aplicación;
  aplicación antes de API; API antes de UI.
- Cada historia termina con una ejecución de pruebas y evidencia en
  `evidence/e2/`.

### Parallel Opportunities

- Setup: T002–T010 en paralelo (archivos distintos).
- Foundational: T012, T021, T022, T023 en paralelo; T011, T013–T020, T024 en
  secuencia por dependencia.
- US1: T025–T031 en paralelo; T032–T034 en paralelo; T035–T041 en secuencia.
- US2: T043–T049 en paralelo; T050–T054 en paralelo; T055–T062 en secuencia.
- US3: T064–T069 en paralelo; T070–T076 en secuencia.
- US4: T078–T082 en paralelo; T083–T085 en secuencia.
- US5: T087–T091 en paralelo; T092–T098 en secuencia.
- US6: T100–T103 en paralelo; T104–T109 en secuencia.
- US7: T111–T114 en paralelo; T115–T122 en secuencia.
- US8: T124–T127 en paralelo; T128–T130 en secuencia.
- Polish: T132–T140 en paralelo; T141–T146 en secuencia.

## Parallel Example: User Story 1

```text
Task: "Contrato de POST /donantes, GET /donantes, POST /convenios y GET /convenios/{convenioId} en tests/contract/test_us1_contratos.py"
Task: "Unitarias de NIT con DV módulo 11 en tests/unit/test_rf01_nit.py"
Task: "Unitarias de Donante y unicidad por organización en tests/unit/test_rf01_donante.py"
Task: "Unitarias de Convenio/Rubro para INV-CON-01 e INV-CON-04 en tests/unit/test_rf02_convenio.py"
Task: "Integración de RF-01, RF-02 y RF-15 en tests/integration/test_rf01_rf02_convenios.py"
Task: "Aislamiento de Donante/Convenio en tests/isolation/test_nfr10_donantes_convenios.py"
Task: "Carga NFR-01 en scripts/load/nfr01_api.js"
```

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Completar Setup (T001–T010).
2. Completar Foundational (T011–T024).
3. Completar US1 (T025–T042).
4. **STOP and VALIDATE**: registrar Donante/Convenio y verificar saldos
   iniciales.
5. Demostrar US1.

### Incremental Delivery

1. Setup + Foundational → base lista.
2. US1 → Donante/Convenio → demo.
3. US2 → Soporte/Propuesta → demo.
4. US3 → Confirmación/Invariantes → demo.
5. US4 → Auditoría → demo.
6. US5 → RAG normativo → demo.
7. US6 → Informe PDF → demo.
8. US7 → MCP → demo.
9. US8 → Anulación → demo.
10. Polish → NFR y evidencia final.

### Parallel Team Strategy

- Una persona en Setup/Foundational.
- Después de Foundational:
  - Persona A: US1 y US3 (fondos y confirmación).
  - Persona B: US2 y US5 (Asistencia IA y RAG).
  - Persona C: US4, US6 y US7 (auditoría, informes y MCP).
  - Persona D: US8 y Polish (anulación y NFR).
- Integrar al final de cada historia con su evidencia.

## Notes

- [P] = archivos distintos, sin dependencia de una tarea incompleta.
- [Story] mapea la tarea a la historia de `spec.md`.
- Cada prueba declara RF/NFR en el nombre o metadatos (E2-04).
- Cada campo restringido de `data-model.md` §14 tiene al menos una cita
  `data-model.md: <tabla>.<columna>` en una tarea de implementación.
- No se modifica `docs/specs/sdd/*.yaml` ni `docs/specs/features/*.feature`.
- El commit solo se hace con `rtm-audit` en 0 errores y la evidencia real en
  `evidence/e2/`.
