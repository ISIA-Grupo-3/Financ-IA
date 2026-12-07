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
