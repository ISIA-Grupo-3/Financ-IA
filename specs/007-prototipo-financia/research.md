# Research: Prototipo funcional de FinancIA (Entregable 2)

**Feature**: `007-prototipo-financia` | **Date**: 2026-12-06

**Purpose**: resolver las decisiones técnicas de Phase 0 para que el plan no
tenga incógnitas pendientes. Ninguna decisión crea requisitos, agregados,
términos ni umbrales nuevos; todas realizan los RF-01..RF-15 y NFR-01..NFR-11
de `docs/specs/sdd/requirements.yaml` y respetan
`docs/specs/sdd/domain-model.yaml` y la constitución 1.1.0.

## R-01. Aislamiento multi-tenant

- **Decisión**: `organizacion_id` es obligatorio en toda tabla de negocio y se
  toma exclusivamente del token JWT (`org` claim). Los repositorios aplican el
  filtro por organización y, como defensa en profundidad, PostgreSQL Row Level
  Security (RLS) se activa en las tablas de negocio con
  `SET LOCAL app.organizacion_id` al inicio de cada transacción. El
  `organizacion_id` nunca se acepta en el cuerpo de la petición ni en la entrada
  de una herramienta MCP.
- **Rationale**: NFR-10 exige 0 fugas en 100 pruebas entre organizaciones. Un
  filtro solo en aplicación es propenso a omisiones; RLS lo refuerza a nivel de
  base.
- **Alternativas consideradas**: filtro solo en aplicación (más simple, pero
  una consulta olvidada filtra datos); una base por organización (aislamiento
  fuerte, pero 50 bases que migrar y respaldar, inviable para el piloto).
- **Consecuencia**: las migraciones deben crear políticas RLS y los tests de
  aislamiento deben conectarse con un rol sin `BYPASSRLS`.

## R-02. Dinero y redondeo

- **Decisión**: `Decimal` en Python y `numeric(14,2)` en PostgreSQL para todo
  valor monetario. Se rechazan valores negativos y escalas mayores a 2. La
  serialización JSON es string decimal (`"500000.00"`) para evitar IEEE-754. El
  redondeo, cuando una operación lo requiera, es `ROUND_HALF_UP` a 2 decimales.
- **Rationale**: el objeto de valor `Dinero` del SDD exige Decimal de 2
  posiciones, COP y no negativo. Los flotantes producirían diferencias de
  céntimos en topes y saldos.
- **Alternativas consideradas**: `float` (descartado por precisión);
  `numeric(14,4)` interno (descartado porque el dominio fija 2 posiciones).

## R-03. NIT y dígito de verificación módulo 11

- **Decisión**: se normaliza el NIT a 10 dígitos (9 de base + 1 de
  verificación). El algoritmo aplica los pesos `[3, 7, 13, 17, 19, 23, 29, 37,
  41]` de izquierda a derecha a los 9 dígitos, suma, calcula `residuo = suma mod
  11`, `dv = 11 - residuo`, y normaliza `dv = 11 → 0`, `dv = 10 → 1`. La
  validación se ejecuta en el objeto de valor `NIT` y en la base con
  `CHECK (nit ~ '^[0-9]{10}$')`. El NIT de ejemplo del SDD,
  `900.123.456-6`, produce `dv = 6`.
- **Rationale**: INV-DON-01 exige NIT de 9 dígitos más dígito de verificación
  módulo 11 y unicidad por organización.
- **Alternativas consideradas**: confiar solo en el `CHECK` de longitud
  (insuficiente para el dígito de verificación); validar en la API solamente
  (deja pasar datos por la vía MCP).

## R-04. Embeddings y búsqueda vectorial

- **Decisión**: embeddings con Google `text-embedding-004` (768 dimensiones)
  a través del mismo proveedor; modelo y dimensión configurables por
  `EMBEDDING_MODEL` y `EMBEDDING_DIMENSIONS`. La columna es `vector(768)`, la
  distancia es coseno (`<=>`) y la relevancia es `1 - distancia_coseno`. El
  índice es HNSW con `vector_cosine_ops`. El umbral es la constante de dominio
  `0.75`; un Fragmento fundamenta solo si `relevancia > 0.75` (INV-NOR-01).
- **Rationale**: RF-08/RF-09/NFR-09 requieren RAG con citas y una frontera
  estricta en 0,75; pgvector evita un almacén adicional (AD-04).
- **Alternativas consideradas**: Qdrant (mejor escala vectorial, pero un
  servicio más y sin necesidad para el corpus del piloto); búsqueda léxica
  (no cumple RAG semántico); umbral `>= 0.75` (contradice INV-NOR-01).

## R-05. Extracción multimodal de soportes

- **Decisión**: Gemini 2.5 Flash recibe el PDF/JPG/PNG como parte multimodal,
  junto con un prompt versionado (`extraccion@1.0.0`) que exige JSON con
  `proveedor`, `nit`, `fecha`, `valor`, `items` y `confianza` por campo. La
  respuesta se valida con un esquema Pydantic antes de crear la
  `PropuestaExtraccion`. No se usa OCR separado.
- **Rationale**: RF-04 exige extraer proveedor, NIT, fecha, valor e ítems con
  confianza por campo; el soporte es PDF/JPG/PNG (SUP-02).
- **Alternativas consideradas**: Tesseract + reglas (peor precisión en
  documentos heterogéneos y más código); GPT-4o-mini (viable, pero se eligió
  Gemini por costo/latencia y multimodalidad, AD-02).

## R-06. Generación de PDF

- **Decisión**: ReportLab genera el PDF del Informe de ejecución con
  convenio, Fecha de corte, Gastos Confirmados, Soportes, totales y Saldos
  disponibles. El PDF se guarda como `bytea`, se calcula SHA-256 y el informe
  queda inmutable.
- **Rationale**: RF-11 exige PDF; ReportLab es puro Python, sin dependencias
  nativas de sistema, adecuado para Windows y contenedores.
- **Alternativas consideradas**: WeasyPrint (HTML/CSS, pero requiere librerías
  nativas); Puppeteer (agrega Node y un navegador al backend).

## R-07. Autenticación, autorización y scopes

- **Decisión**: JWT firmado con HS256 en desarrollo y RS256 en despliegue,
  claims `sub` (usuario), `org` (organización), `rol` y `scope`. El API valida
  firma, expiración y claims; el servidor MCP reenvía el token del cliente al
  API, de modo que los permisos son los mismos. Scopes:
  - `fondos:read`: consultar Donante, Convenio, Rubro y Saldo disponible.
  - `fondos:write`: registrar Donante y Convenio (tesorero humano).
  - `gastos:propose`: crear Gasto Propuesto y solicitar extracción (agente).
  - `gastos:write`: confirmar o anular Gasto (humano).
  - `gastos:read`: listar y consultar Gastos.
  - `informes:read`: consultar y descargar Informes.
  - `informes:generate`: generar un Informe de ejecución.
  - `normativa:read`: consultar la Asesoría Normativa.
  - `auditoria:read`: consultar la bitácora.
- **Rationale**: NFR-10 y la constitución III exigen que el agente no confirme;
  el scope es la frontera verificable. No se implementa SSO corporativo
  (fuera de alcance).
- **Alternativas consideradas**: sesiones en servidor (más estado y cookies);
  API keys por cliente (no expresan usuario ni rol).

## R-08. Idempotencia

- **Decisión**: las mutaciones (`POST /gastos`,
  `POST /gastos/{id}/confirmacion`, `POST /gastos/{id}/anulacion`,
  `POST /informes`) aceptan `Idempotency-Key`. Se guarda
  `(organizacion_id, clave)` con hash del request y la respuesta; una repetición
  con el mismo hash devuelve la respuesta original y una repetición con hash
  distinto devuelve 409. La clave expira a las 24 h.
- **Rationale**: NFR-06 y NFR-11 implican reintentos de cliente y concurrencia;
  sin idempotencia un reintento podría duplicar un Gasto o una Confirmación.
- **Alternativas consideradas**: no implementar idempotencia (riesgo de
  duplicados); deduplicar por hash de negocio (frágil ante correcciones).

## R-09. Concurrencia de confirmaciones

- **Decisión**: bloqueo optimista con `convenios.version` (AD-06). La
  transacción actualiza el Rubro y el Convenio, inserta el Gasto Confirmado, la
  auditoría y el evento. Si el `UPDATE` condicional afecta 0 filas, reintenta
  hasta 3 veces con backoff 10/20/40 ms; si persiste, 409
  `CONFLICTO_CONCURRENCIA`. La restricción `ejecutado <= tope` es la última
  defensa.
- **Rationale**: NFR-11 exige 0 sobre-ejecuciones con 50 confirmaciones
  simultáneas; NFR-01 exige latencia P95 ≤ 300 ms, por lo que no conviene
  retener locks largos.
- **Alternativas consideradas**: `SELECT FOR UPDATE` (correcto pero serializa
  y puede disparar la latencia); lock distribuido con Redis (infraestructura
  extra y punto único de fallo).

## R-10. Eventos y outbox

- **Decisión**: eventos de dominio `GastoConfirmado` y `PropuestaEmitida` se
  escriben en `outbox_eventos` en la misma transacción. Un despachador en
  proceso los publica a consumidores idempotentes (`eventos_consumidos`) con
  reintentos y backoff. Sin broker (AD-03).
- **Rationale**: RF-13 y RF-11 dependen de que la confirmación y sus efectos no
  se pierdan; el outbox da durabilidad sin Kafka/RabbitMQ.
- **Alternativas consideradas**: publicar después del commit sin outbox
  (pierde eventos si el proceso cae); broker externo (más operación).

## R-11. Observabilidad y redacción

- **Decisión**: structlog en JSON con `timestamp`, `level`, `request_id`,
  `trace_id`, `organizacion_id`, `usuario_id`, `ruta`, `metodo`, `status` y
  `duracion_ms`. OpenTelemetry propaga `trace_id`. Un filtro de redacción
  elimina NIT, nombres, correos, contenido de soportes y texto de documentos de
  los logs; la auditoría de negocio guarda IDs, acción y cambios permitidos.
- **Rationale**: NFR-10 y la restricción de logs sin datos personales ni
  contenido de documentos.
- **Alternativas consideradas**: logs de texto libre (no consultables y con
  riesgo de PII); logging solo en la API (el MCP también debe trazarse).

## R-12. Errores y Problem Details

- **Decisión**: los errores de negocio se modelan como excepciones de dominio y
  se traducen a `application/problem+json` (RFC 9457) con `type`, `title`,
  `status`, `detail`, `instance`, `codigo`, `request_id` y `trace_id`. Los
  cinco códigos de negocio son `SOBRE_EJECUCION`, `FUERA_DE_VIGENCIA`,
  `LIMITE_ADMINISTRATIVO`, `SOPORTE_INVALIDO` y
  `GASTO_CONFIRMADO_INMUTABLE`. Los códigos técnicos
  (`SOLICITUD_INVALIDA`, `RECURSO_DUPLICADO`, `NO_ENCONTRADO`,
  `NO_AUTENTICADO`, `SIN_PERMISO`, `CONFLICTO_CONCURRENCIA`,
  `LLM_NO_DISPONIBLE`) no son reglas de negocio y se documentan como soporte.
- **Rationale**: formato uniforme para API y MCP, y trazabilidad con
  `request_id`/`trace_id`.
- **Alternativas consideradas**: errores ad hoc por endpoint (inconsistencia
  para el cliente MCP); solo códigos HTTP sin cuerpo (pierde el detalle de
  negocio).

## R-13. Estrategia de pruebas y evidencia

- **Decisión**:
  - Unitarias de dominio para objetos de valor e invariantes.
  - Integración con PostgreSQL real (Testcontainers) para repositorios,
    transacciones, RLS y endpoints.
  - Contrato OpenAPI con `schemathesis` o validación de esquemas, y contrato MCP
    que verifica exactamente 5 herramientas.
  - BDD con `pytest-bdd` sobre `docs/specs/features/*.feature`; cada escenario
    Must tiene una prueba asociada (E2-04).
  - Aislamiento multi-tenant: 100 intentos cruzados (NFR-10).
  - Concurrencia: 50 confirmaciones simultáneas (NFR-11).
  - Resiliencia: proveedor simulado 503 (NFR-06).
  - Carga: k6 para NFR-01, NFR-02, NFR-03 y NFR-04.
  - Calidad RAG y exactitud: scripts deterministas sobre conjuntos etiquetados.
- **Rationale**: la constitución V y E2-04/E2-05 exigen verificación
  determinista externa y evidencia reproducible.
- **Alternativas consideradas**: solo pruebas manuales (no reproducibles); solo
  mocks (no detectan RLS, locks ni SQL real).

## R-14. Despliegue y configuración

- **Decisión**: Docker Compose con `postgres`, `api`, `mcp` y `web`. La API y el
  MCP son procesos separados; el MCP no tiene credenciales de base de datos,
  solo la URL de la API y el token del cliente. Las migraciones se ejecutan con
  Alembic al arrancar. `.env.example` documenta las variables sin secretos:
  `DATABASE_URL`, `JWT_SECRET`, `JWT_ALGORITHM`, `LLM_PROVIDER`, `LLM_MODEL`,
  `GOOGLE_API_KEY`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSIONS`, `API_BASE_URL`,
  `LOG_LEVEL`, `ENVIRONMENT`.
- **Rationale**: E2-03 exige que el agente no tenga acceso directo a la base;
  separar el proceso MCP lo hace verificable.
- **Alternativas consideradas**: MCP dentro del proceso API (más simple, pero
  difumina la frontera y el agente compartiría credenciales de base).

## R-15. Frontend y flujo de usuario

- **Decisión**: React 18 con Vite en JavaScript, React Router 6, TanStack Query
  para estado de servidor y CSS modules. Pantallas: donantes, convenios con
  rubros y saldos, carga de soporte con propuesta y confianza por campo,
  confirmación/corrección, anulación, auditoría, informe PDF y consulta
  normativa. El frontend nunca llama a la base; solo a la API.
- **Rationale**: la spec exige una SPA React 18/Vite y el recorrido de 10 pasos
  debe ser demostrable en navegador.
- **Alternativas consideradas**: Next.js (SSR innecesario para el piloto);
  TypeScript (la misión fija JavaScript).

## R-16. Fechas y zona horaria

- **Decisión**: `date` para fechas de negocio (vigencia, fecha del Soporte,
  Fecha de corte) y `timestamptz` para marcas técnicas. La zona de presentación
  es `America/Bogota`; el almacenamiento de marcas técnicas es UTC.
- **Rationale**: la vigencia y la fecha del Soporte se comparan por día, no por
  instante; mezclar zonas produciría rechazos `FUERA_DE_VIGENCIA` incorrectos.
- **Alternativas consideradas**: `timestamp` sin zona (ambiguo); comparar
  `timestamptz` por rangos de día (más frágil).

## R-17. Medición de NFR y evidencia

- **Decisión**: cada NFR tiene un script versionado y una salida real en
  `evidence/e2/`:
  - `scripts/load/nfr01_api.js`, `nfr02_asistente.js`, `nfr04_throughput.js`.
  - `scripts/extraction/nfr03_extraccion.py`, `nfr08_exactitud.py`.
  - `scripts/rag/nfr09_fundamentacion.py`.
  - `scripts/concurrency/nfr11_confirmaciones.js`.
  - `scripts/monitor/nfr05_disponibilidad.py`.
  - `scripts/backup/nfr07_restauracion.py`.
  - `scripts/resilience/nfr06_llm.py` (envuelve la suite de resiliencia).
  - `scripts/security/nfr10_aislamiento.py` (envuelve la suite de aislamiento).
- **Rationale**: E2-05 exige medir con script y guardar fecha, comando y salida;
  un NFR sin medición no se declara cumplido.
- **Alternativas consideradas**: declarar los NFR por diseño (incumple E2-05);
  medir solo con herramientas manuales (no reproducible).

## R-18. Corte del Informe de ejecución

- **Decisión**: el Informe incluye los Gastos con `estado = 'Confirmado'` y
  `fecha_soporte <= fecha_corte`; excluye los `Anulado`. Los Saldos disponibles
  se calculan como `tope - SUM(valor de las LineaInforme del Rubro incluidas
  hasta el corte)`, no leyendo el `rubros.ejecutado` actual. La generación se
  ejecuta en una transacción `REPEATABLE READ` para obtener una foto
  consistente mientras hay confirmaciones concurrentes.
- **Rationale**: RF-11 exige un Informe "a una Fecha de corte" con Gastos,
  Soportes, totales y Saldos; usar la fecha del Soporte hace que el corte sea
  reproducible y que el Informe pueda regenerarse para otra fecha sin alterar
  el anterior (INV-INF-01).
- **Alternativas consideradas**: filtrar por `confirmado_at` (el corte
  dependería del momento de la confirmación, no de la fecha del hecho);
  incluir todos los Confirmados sin filtrar (la Fecha de corte no tendría
  efecto); leer `rubros.ejecutado` (mezcla ejecución posterior al corte).

## R-19. Aviso de extracción no disponible

- **Decisión**: `POST /gastos` responde en ≤ 1.000 ms con el Gasto `Propuesto`
  y `estadoExtraccion` (`EnProceso` o `NoDisponible`). La extracción corre
  fuera del request; si el proveedor falla, el Gasto se actualiza a
  `estadoExtraccion = NoDisponible` y la UI consulta `GET /gastos/{id}` cada
  1 s, de modo que el aviso al tesorero se muestra en ≤ 1.000 ms desde que el
  estado cambia. El registro manual queda disponible siempre.
- **Rationale**: NFR-06 exige 3 reintentos 1/2/4 s, circuito 5 fallos/60 s
  abierto 30 s, aviso ≤ 1.000 ms y registro manual; hacer la extracción
  síncrona haría que el request esperara hasta 7 s de reintentos.
- **Alternativas consideradas**: extracción síncrona (rompe el aviso ≤ 1.000 ms
  y bloquea el request); notificaciones push (fuera de alcance del prototipo).

## Resumen de resolución de incógnitas

| Tema | Resolución |
| :--- | :--- |
| Lenguaje y versión | Python 3.12 + JavaScript ES2022 |
| Framework API | FastAPI + SQLAlchemy 2 async |
| Base de datos | PostgreSQL 16 + pgvector |
| Frontend | React 18 + Vite |
| MCP | SDK Python `mcp`, proceso separado |
| LLM | Gemini 2.5 Flash detrás de `LLMProvider` |
| Embeddings | `text-embedding-004`, 768 dimensiones |
| Dinero | `Decimal(14,2)` COP no negativo |
| NIT | 9 dígitos + DV módulo 11 |
| Concurrencia | Bloqueo optimista `version` |
| Eventos | Outbox en PostgreSQL + bus en proceso |
| Errores | Problem Details RFC 9457 |
| RAG | Coseno con umbral estricto > 0,75 |
| Pruebas | pytest/pytest-bdd/Testcontainers + k6 |
| Despliegue | Docker Compose |

**Incógnitas pendientes**: 0.
