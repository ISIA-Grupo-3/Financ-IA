# Decisiones de arquitectura del Entregable 2 (AD-01..AD-07)

**Proyecto**: FinancIA — ISIA 2026-II, Grupo 3
**Entregable**: 2 — Prototipo funcional
**Fecha**: 2026-12-06
**Fuente de verdad**: `.specify/memory/constitution.md` (v1.1.0),
`docs/specs/sdd/domain-model.yaml`, `docs/specs/sdd/requirements.yaml` y
`specs/007-prototipo-financia/{spec.md,plan.md,research.md}`.

**Regla**: estas siete decisiones no crean requisitos, agregados, términos ni
umbrales. Realizan los RF-01..RF-15 y NFR-01..NFR-11 del Entregable 1 y se
justifican contra las metas de latencia, throughput, disponibilidad, costo y
complejidad operativa del piloto (SUP-01: 50 ESAL, 5 usuarios, 20 RPS API,
2 RPS asistente).

---

## AD-01 — Monolito modular frente a microservicios

### Contexto

Seis bounded contexts (GestionFondos, EjecucionGastos, AsistenciaIA,
AsesoriaNormativa, RendicionCuentas, IdentidadAuditoria) deben operar con
transacciones que cruzan saldo, gasto, auditoría y evento. El piloto tiene 50
ESAL y 20 RPS; el equipo es pequeño y el plazo del Entregable 2 es corto.

### Alternativas consideradas

1. **Microservicios por bounded context**: 6 servicios, API gateway, broker y
   bases separadas. Aislamiento fuerte y escalado independiente, pero 6
   despliegues, 6 bases, sagas para confirmar el Gasto y una carga operativa
   desproporcionada para el piloto.
2. **Monolito modular**: un despliegue de API y un proceso MCP, un PostgreSQL,
   módulos con fronteras verificadas por `import-linter`. Transacción ACID única
   para confirmar el Gasto y descontar el Saldo.
3. **Funciones serverless por caso de uso**: escala a cero, pero arranque en
   frío, límites de tiempo y dificultad para transacciones y conexiones a
   PostgreSQL.

### Decisión

Monolito modular. La API y el servidor MCP son procesos separados; los seis
contextos comparten PostgreSQL y se comunican por puertos, contratos publicados
y eventos en proceso. Ningún contexto importa `domain` ni `application` de otro
(contexto E2-03). Las tablas viven en esquemas por contexto y las referencias
cruzadas son por ID, sin FK.

### Consecuencias

- **Positivas**: una sola transacción ACID para la Confirmación y el Saldo; sin
  latencia de red entre contextos; una sola base que respaldar; operación
  simple para 50 ESAL; menos piezas que pueden fallar.
- **Negativas**: no hay escalado independiente por contexto y hay riesgo de
  acoplamiento. Mitigación: módulos con dependencias explícitas, contratos
  versionados, eventos y pruebas de arquitectura que fallan si un contexto
  importa otro.
- **Costo**: un solo clúster PostgreSQL y dos procesos; menor que 6 servicios +
  broker.
- **Complejidad operativa**: baja; Docker Compose con 4 servicios.

### NFR habilitado

NFR-01 (sin saltos de red), NFR-04 (throughput), NFR-05 (disponibilidad),
NFR-07 (una sola copia de seguridad) y NFR-11 (transacción única con bloqueo
optimista).

---

## AD-02 — Gemini 2.5 Flash frente a GPT-4o-mini, Llama autoalojado y Claude

### Contexto

RF-04 exige extraer proveedor, NIT, fecha, valor e ítems de un Soporte
PDF/JPG/PNG con Confianza por campo; RF-08/RF-09 exigen RAG con citas y
SinFundamento. El piloto necesita multimodalidad, latencia y costo bajos, y un
proveedor que no obligue a operar GPU.

### Alternativas consideradas

1. **GPT-4o-mini**: buena relación costo/latencia y salida estructurada, pero
   otro proveedor y otra cuota; no se eligió por el costo multimodal y la
   integración con Google AI Studio ya disponible.
2. **Llama 3.x autoalojado**: control y costo marginal bajo a escala, pero
   requiere GPU, MLOps, arranque y mantenimiento; inviable para el piloto.
3. **Claude 3.5/4 Sonnet**: buena calidad y multimodalidad, pero mayor costo
   por token y latencia para 50 soportes.
4. **Gemini 2.5 Flash**: multimodal PDF/JPG/PNG, latencia y costo adecuados,
   disponible en Google AI Studio y con salida estructurada.

### Decisión

Gemini 2.5 Flash mediante `google-genai`, modelo configurable por `LLM_MODEL`
(por defecto `gemini-3.5-flash-lite`), siempre detrás del puerto `LLMProvider`. El
adaptador simulado se usa en pruebas y en demostración local
(`LLM_PROVIDER=simulado`); **no** es un fallback de producción. Los prompts se
versionan (`extraccion@1.0.0`) y se guardan con la Propuesta.

### Consecuencias

- **Positivas**: extracción multimodal sin OCR propio; menor costo operativo;
  el puerto permite cambiar de proveedor sin tocar dominio ni aplicación;
  adaptador simulado para pruebas deterministas.
- **Negativas**: dependencia de un proveedor externo, cuotas y residencia de
  datos. Mitigación: contrato `LLMProvider`, prompts versionados, revisión de
  términos, timeout/reintentos/circuit breaker y degradación a registro manual.
- **Costo**: por token, acotado por 50 ESAL y 2 RPS en el asistente.
- **Complejidad operativa**: baja; no hay GPU ni modelo que mantener.

### NFR habilitado

NFR-02 (latencia del asistente), NFR-03 (latencia de extracción), NFR-06
(tolerancia a fallos), NFR-08 (exactitud) y NFR-09 (fundamentación).

---

## AD-03 — Eventos de dominio en proceso frente a broker

### Contexto

`GastoConfirmado` (EjecucionGastos) alimenta RendicionCuentas y la auditoría;
`PropuestaEmitida` (AsistenciaIA) alimenta la auditoría y la UI. Los eventos no
pueden perderse si el proceso cae después del commit.

### Alternativas consideradas

1. **Broker externo (Kafka o RabbitMQ)**: durabilidad y desacoplamiento, pero
   un servicio más que operar, configurar y respaldar; sobredimensionado para
   50 ESAL.
2. **Llamadas síncronas entre contextos**: simples, pero acoplan y hacen que un
   fallo de RendicionCuentas bloquee la Confirmación.
3. **Bus en proceso con outbox en PostgreSQL**: el evento se escribe en la misma
   transacción y un despachador lo publica; sin broker.

### Decisión

Bus de eventos en proceso con outbox transaccional en PostgreSQL. Los eventos
se guardan en `shared.outbox_eventos` en la misma transacción del cambio; un
despachador en proceso los publica a consumidores idempotentes que deduplican
por `(consumer, eventId)` en `shared.eventos_consumidos`. No hay broker
externo.

### Consecuencias

- **Positivas**: no se agrega infraestructura; los eventos sobreviven a una
  caída; entrega al menos una vez; la Confirmación no depende de un consumidor.
- **Negativas**: consistencia eventual y latencia de polling (~100 ms); el
  orden solo se garantiza por agregado. Mitigación: reintentos con backoff,
  deduplicación y alerta tras 5 intentos.
- **Costo**: cero servicios adicionales.
- **Complejidad operativa**: baja; una tabla y un despachador.

### NFR habilitado

NFR-01 (no se agrega latencia de broker), NFR-04 (throughput), NFR-05
(disponibilidad) y NFR-07 (el outbox se respalda con la base).

---

## AD-04 — PostgreSQL + pgvector como único almacén frente a Postgres + Mongo + Qdrant

### Contexto

El prototipo necesita transacciones ACID (saldos y confirmaciones), documentos
flexibles (campos extraídos y cambios de auditoría), búsqueda vectorial (RAG) y
almacenamiento de soportes/PDF de hasta 10 MB. El equipo quiere minimizar la
operación.

### Alternativas consideradas

1. **PostgreSQL + MongoDB + Qdrant**: cada motor para su fortaleza, pero tres
   sistemas que operar, respaldar y mantener consistentes; tres puntos de
   fallo y tres facturas.
2. **PostgreSQL + sistema de archivos u objeto externo**: descarga la base,
   pero agrega un almacén que respaldar y una referencia que puede romperse.
3. **PostgreSQL 16 + pgvector como único almacén**: ACID, `jsonb`, `bytea` y
   búsqueda vectorial en un solo motor.

### Decisión

Un solo PostgreSQL 16 con pgvector. Los soportes y PDF se guardan como `bytea`
(≤ 10 MB), los payloads flexibles en `jsonb`, los embeddings en `vector(768)`
con índice HNSW y las migraciones con Alembic. No hay MongoDB, Qdrant ni
almacén de objetos en el prototipo.

### Consecuencias

- **Positivas**: ACID, una sola copia de seguridad, una sola tecnología que
  operar, búsqueda vectorial suficiente para el corpus del piloto, y
  transacciones que abarcan saldo, gasto, auditoría y outbox.
- **Negativas**: la base crece con los soportes y el índice HNSW consume
  memoria. Mitigación: límite de 10 MB, TOAST, índice HNSW, monitoreo de
  tamaño y migración futura de blobs a objeto sin cambiar el dominio.
- **Costo**: una instancia; menor que tres motores.
- **Complejidad operativa**: baja; una sola tecnología y un solo respaldo.

### NFR habilitado

NFR-01 (consultas locales), NFR-05 (disponibilidad), NFR-07 (RPO/RTO con una
base), NFR-09 (RAG con pgvector) y NFR-10 (cifrado y aislamiento en un solo
almacén).

---

## AD-05 — Tolerancia a fallos con reintentos, circuit breaker, idempotencia y fallback frente a reintento simple o cola

### Contexto

El proveedor LLM puede responder 503 o agotar el tiempo. NFR-06 exige 3
reintentos a 1, 2 y 4 s, circuito abierto 30 s tras 5 fallos en 60 s, aviso
≤ 1.000 ms y registro manual disponible. NFR-11 exige que los reintentos del
cliente no dupliquen confirmaciones.

### Alternativas consideradas

1. **Reintento simple**: fácil, pero sin circuit breaker el sistema insiste
   contra un proveedor caído y el usuario espera sin límite.
2. **Cola de trabajos con workers**: desacopla y reintenta, pero agrega un
   worker, una cola y un estado más que operar.
3. **Cadena de resiliencia**: timeout, reintentos 1/2/4 s, circuit breaker
   5 fallos/60 s abierto 30 s, idempotencia y degradación a registro manual.

### Decisión

Cadena de resiliencia en el adaptador del proveedor LLM. La extracción es
asíncrona: la API responde en ≤ 1.000 ms con el Gasto Propuesto y el aviso de
extracción en proceso; los reintentos ocurren fuera del request. Si el circuito
está abierto o se agotan los reintentos, el Gasto queda Propuesto y se habilita
el registro manual. El adaptador simulado **no** sustituye datos reales en
producción; solo se usa con `LLM_PROVIDER=simulado` en pruebas/demostración.
Las mutaciones aceptan `Idempotency-Key` y se deduplican por organización.

### Consecuencias

- **Positivas**: el usuario no espera 12 s para saber que el proveedor falló;
  no se generan datos falsos; los reintentos del cliente no duplican gastos;
  el sistema se recupera solo cuando el proveedor vuelve.
- **Negativas**: el estado del circuit breaker es local al proceso; con varias
  instancias se necesita un almacén compartido. Mitigación: una instancia en
  el piloto y migración futura a un breaker compartido.
- **Costo**: sin infraestructura adicional.
- **Complejidad operativa**: media; se prueba con un proveedor simulado 503.

### NFR habilitado

NFR-02 (no bloquear el asistente), NFR-03 (extracción asíncrona), NFR-04
(throughput), NFR-06 (reintentos/circuito/aviso) y NFR-11 (idempotencia).

---

## AD-06 — Bloqueo optimista frente a SELECT FOR UPDATE y lock distribuido

### Contexto

NFR-11 exige 0 sobre-ejecuciones con 50 confirmaciones simultáneas sobre el
mismo Rubro. NFR-01 exige P95 ≤ 300 ms, por lo que no conviene retener locks
largos. La Confirmación actualiza el Rubro, el Convenio, el Gasto, la auditoría
y el outbox en una sola transacción.

### Alternativas consideradas

1. **`SELECT ... FOR UPDATE` sobre Convenio y Rubro**: correcto y simple, pero
   serializa las confirmaciones y puede disparar la latencia; bajo 50
   concurrentes se forman colas de locks.
2. **Lock distribuido con Redis/Redlock**: permite coordinar varias instancias,
   pero agrega Redis, un punto único de fallo y una dependencia extra.
3. **Bloqueo optimista con columna `version` en Convenio**: cada transacción
   lee la versión, valida y actualiza condicionalmente; si hay conflicto,
   reintenta.

### Decisión

Bloqueo optimista. La Confirmación lee el Convenio y sus Rubros, valida
INV-CON-02/03/04, actualiza `rubros.ejecutado`, incrementa
`convenios.version` con `WHERE id = :id AND version = :version`, inserta el
Gasto Confirmado, la auditoría y el evento en la misma transacción. Si el
`UPDATE` afecta 0 filas, reintenta hasta 3 veces con backoff 10/20/40 ms; si
persiste, devuelve 409 `CONFLICTO_CONCURRENCIA`. La restricción
`CHECK (rubros.ejecutado <= rubros.tope)` es la última línea de defensa.

### Consecuencias

- **Positivas**: no se retienen locks largos; buen throughput; 0
  sobre-ejecuciones incluso con 50 confirmaciones simultáneas; no se agrega
  Redis; el saldo nunca queda negativo.
- **Negativas**: bajo contención puede haber conflictos y reintentos; algunos
  clientes recibirán 409 y deberán reintentar. Mitigación: reintento acotado,
  backoff y Problem Details claro; la prueba NFR-11 mide 0 sobre-ejecuciones,
  no que las 50 confirmaciones tengan éxito.
- **Costo**: sin infraestructura adicional.
- **Complejidad operativa**: baja; una columna y un patrón conocido.

### NFR habilitado

NFR-01 (transacciones cortas), NFR-04 (throughput), NFR-05 (sin Redis) y
NFR-11 (consistencia concurrente).

---

## AD-07 — Máquina de estados explícita frente a LangGraph

### Contexto

El Entregable 1 dibujó un agente orquestador LangGraph para el recorrido
"leer soporte → extraer → proponer imputación → verificar saldo → pedir
confirmación humana". En el Entregable 2, C8 exige que ese recorrido sea una
máquina de estados explícita, testeable sin LLM y expuesta en
`POST /api/v1/asistente/flujo`; además, la constitución III y E2-03 prohíben
que el agente escriba en la base de datos o confirme Gastos.

### Alternativas consideradas

1. **LangGraph**: grafo y runtime con nodos, aristas condicionales,
   checkpointing y estado persistente. Aporta paralelismo y reanudación, pero
   agrega una dependencia, un almacén de estado y un modelo de ejecución que
   este flujo de cinco pasos no necesita; también dificulta demostrar
   estáticamente que no hay acceso directo a PostgreSQL.
2. **Función secuencial**: la más simple, pero no hace explícitos los estados,
   las transiciones ni los puntos de fallo; no permite auditar el paso a paso
   ni probar transiciones inválidas.
3. **Máquina de estados explícita con tabla de transiciones**: enums de estado
   y paso, tabla `(estado, paso, éxito) -> estado`, puertos inyectados para
   Gasto, extracción, propuesta y Saldo, y una prueba unitaria por transición.

### Decisión

Se implementa una máquina de estados explícita en
`src/financia/contexts/asistencia_ia/application/flujo.py`, con los estados
`Iniciado`, `SoporteLeido`, `Extraido`, `ImputacionPropuesta`,
`SaldoVerificado`, `EsperandoConfirmacionHumana`, `Bloqueado` y `Degradado`.
El flujo termina en `EsperandoConfirmacionHumana` o `Bloqueado`/`Degradado` y
nunca llama a la Confirmación. La API lo expone en
`POST /api/v1/asistente/flujo`; la Confirmación sigue siendo
`POST /api/v1/gastos/{gastoId}/confirmacion` con scope humano `gastos:write`.

### Consecuencias

- **Positivas**: ejecución determinista y testeable sin LLM, red ni base de
  datos; las transiciones inválidas fallan; el agente no puede confirmar; no
  se agrega runtime ni estado persistente; el paso a paso queda en la respuesta
  y en la auditoría (`efectoContable = "ninguno"`).
- **Negativas**: no hay checkpointing, ramas paralelas ni reanudación
  automática; si el flujo crece a muchos pasos o requiere espera humana
  duradera, habrá que evaluar un motor de workflow. Mitigación: la tabla de
  transiciones y los puertos permiten sustituir la orquestación sin tocar
  dominio.
- **Costo**: cero infraestructura adicional.
- **Complejidad operativa**: baja; un módulo, un router y pruebas unitarias.

### Diferencia E1 vs. E2 para el informe

El E1 diseñó un agente LangGraph; el E2 construyó una máquina de estados
explícita. No es una funcionalidad faltante: es una simplificación deliberada
para un flujo finito, determinista y auditable, coherente con la constitución
III (la IA solo propone) y con E2-03 (el agente no accede a la base). El
informe debe presentar esta diferencia como decisión de arquitectura (AD-07),
no como deuda técnica oculta.

### NFR habilitado

NFR-02 (sin runtime adicional en la ruta del asistente), NFR-06 (degradación
explícita a registro manual) y RF-04, RF-05 y RF-12 (propuesta y herramientas
MCP sin confirmación).

---

## Tabla comparativa

| Decisión | Alternativa descartada | Criterio (latencia P95, throughput, disponibilidad, costo, complejidad operativa) | Meta del Entregable 1 que protege |
| :--- | :--- | :--- | :--- |
| **AD-01** Monolito modular | Microservicios por bounded context con broker y 6 bases | P95: menor (sin saltos de red). Throughput: suficiente para 20 RPS. Disponibilidad: menos piezas. Costo: menor. Complejidad: baja. | NFR-01, NFR-04, NFR-11 |
| **AD-02** Gemini 2.5 Flash | GPT-4o-mini, Llama autoalojado, Claude Sonnet | P95: multimodal con latencia adecuada. Throughput: 2 RPS asistente. Disponibilidad: dependencia externa con fallback manual. Costo: por token, sin GPU. Complejidad: baja. | NFR-02, NFR-03, NFR-06, NFR-08 |
| **AD-03** Eventos en proceso + outbox | Broker externo (Kafka/RabbitMQ) | P95: sin salto de broker. Throughput: suficiente. Disponibilidad: evento durable en la base. Costo: cero servicios extra. Complejidad: baja. | NFR-01, NFR-04, NFR-07 |
| **AD-04** PostgreSQL + pgvector único | PostgreSQL + MongoDB + Qdrant | P95: consultas locales. Throughput: suficiente para 50 ESAL. Disponibilidad: un solo motor. Costo: una instancia. Complejidad: baja. | NFR-01, NFR-05, NFR-07, NFR-09 |
| **AD-05** Reintentos + circuit breaker + idempotencia + degradación | Reintento simple o cola de trabajos | P95: no bloquea el request. Throughput: estable. Disponibilidad: se recupera y degrada. Costo: sin infraestructura. Complejidad: media. | NFR-02, NFR-03, NFR-06, NFR-11 |
| **AD-06** Bloqueo optimista (`version`) | `SELECT FOR UPDATE` o lock distribuido con Redis | P95: transacciones cortas. Throughput: alto con reintentos. Disponibilidad: sin Redis. Costo: sin infraestructura. Complejidad: baja. | NFR-01, NFR-04, NFR-11 |
| **AD-07** Máquina de estados explícita | LangGraph o función secuencial | P95: sin runtime de grafo. Throughput: suficiente para 2 RPS. Disponibilidad: sin estado persistente. Costo: cero. Complejidad: baja y auditable. | RF-04, RF-05, RF-12; NFR-02, NFR-06 |

## Trazabilidad de las decisiones

| Decisión | RF relacionados | NFR relacionados | Artefacto de verificación |
| :--- | :--- | :--- | :--- |
| AD-01 | RF-01..RF-15 | NFR-01, NFR-04, NFR-05, NFR-07, NFR-11 | `plan.md`, pruebas de arquitectura, `scripts/load/` |
| AD-02 | RF-04, RF-05, RF-08, RF-09, RF-10 | NFR-02, NFR-03, NFR-06, NFR-08, NFR-09 | `contracts/mcp-tools.md`, `tests/resilience/`, `scripts/extraction/` |
| AD-03 | RF-04, RF-05, RF-06, RF-11, RF-13 | NFR-01, NFR-04, NFR-05, NFR-07 | `contracts/eventos.md`, pruebas de outbox |
| AD-04 | RF-03, RF-08, RF-09, RF-10, RF-11 | NFR-01, NFR-05, NFR-07, NFR-09, NFR-10 | `data-model.md`, migraciones, `scripts/rag/` |
| AD-05 | RF-03, RF-04, RF-05, RF-06 | NFR-02, NFR-03, NFR-04, NFR-06, NFR-11 | `tests/resilience/test_nfr06_llm.py`, `scripts/load/` |
| AD-06 | RF-06, RF-07, RF-14, RF-15 | NFR-01, NFR-04, NFR-05, NFR-11 | `scripts/concurrency/nfr11_confirmaciones.js`, `tests/concurrency/` |
| AD-07 | RF-04, RF-05, RF-12 | NFR-02, NFR-06 | `src/financia/contexts/asistencia_ia/application/flujo.py`, `tests/unit/test_c8_flujo.py`, `tests/integration/test_c8_flujo.py` |

## Riesgos abiertos y mitigaciones

| Riesgo | Decisión afectada | Mitigación |
| :--- | :--- | :--- |
| Cuota o latencia variable de Gemini | AD-02, AD-05 | Timeout, reintentos 1/2/4 s, circuit breaker, extracción asíncrona y registro manual. |
| Contención del bloqueo optimista | AD-06 | Reintento 3 veces con backoff, `CHECK ejecutado <= tope`, 409 claro y prueba NFR-11. |
| Crecimiento de la base por soportes | AD-04 | Límite de 10 MB, TOAST, retención y migración futura de blobs. |
| Fugas entre organizaciones | AD-01, AD-04 | `organizacion_id` obligatorio, RLS y 100 pruebas de aislamiento (NFR-10). |
| Deriva del umbral RAG 0,75 | AD-02, AD-04 | Constante de dominio y `CHECK umbral_relevancia = 0.750`; prueba del borde exacto. |
| Estado del circuit breaker local | AD-05 | Una instancia en el piloto; breaker compartido en una iteración futura. |
| Crecimiento del flujo más allá de cinco pasos | AD-07 | La tabla de transiciones y los puertos permiten migrar a un motor de workflow sin tocar dominio; hoy el flujo es finito y auditable. |
| Identidad humana en MCP con autenticación por cabeceras del prototipo | AD-01, AD-07 | En producción se sustituirá por JWT; el agente no envía `X-Actor-Tipo: Humano` ni `gastos:write` y recibe 403. |
