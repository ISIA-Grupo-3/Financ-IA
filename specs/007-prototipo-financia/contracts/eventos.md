# Contrato de eventos de dominio (Entregable 2)

**Feature**: `007-prototipo-financia` | **Date**: 2026-12-06

**Alcance**: eventos publicados por los bounded contexts para comunicarse sin
importar `domain` ni `application` de otro contexto (E2-03). Se implementan con
outbox transaccional en PostgreSQL y un despachador en proceso (AD-03); no hay
broker externo. La entrega es al menos una vez y los consumidores deduplican
por `eventId`.

**Eventos**: `GastoConfirmado` (EjecucionGastos) y `PropuestaEmitida`
(AsistenciaIA). Cualquier otro cambio de estado se registra en la bitácora
`RegistroAuditoria`; no se inventan eventos adicionales en el prototipo.

## 1. Sobre común

Todo evento usa el mismo sobre (`envelope`):

| Campo | Tipo | Obligatorio | Descripción |
| :--- | :--- | :---: | :--- |
| `eventId` | string uuid | Sí | Identificador único del evento; clave de deduplicación. |
| `eventType` | string | Sí | `GastoConfirmado` o `PropuestaEmitida`. |
| `eventVersion` | integer | Sí | Versión del esquema; inicia en `1`. |
| `occurredAt` | string date-time | Sí | Instante UTC en que ocurrió el hecho. |
| `aggregateType` | string | Sí | `Gasto` o `PropuestaExtraccion`. |
| `aggregateId` | string uuid | Sí | ID del agregado que originó el evento. |
| `organizacionId` | string uuid | Sí | Tenant; nunca se acepta del cliente. |
| `requestId` | string | Sí | Correlación de la petición. |
| `traceId` | string | Sí | Correlación de traza. |
| `payload` | object | Sí | Cuerpo específico del evento. |

**Persistencia**: el sobre y el payload se guardan en
`shared.outbox_eventos.payload`; el despachador publica el objeto completo. El
`eventId` es único (`ux_outbox_event_id`). Los consumidores registran
`(consumer, eventId)` en `shared.eventos_consumidos` para no repetir efectos.

**Orden**: se garantiza orden por `aggregateId`; no se garantiza orden global.

**Entrega**: al menos una vez. Reintentos con backoff exponencial; tras 5
intentos el evento queda con `published_at = NULL`, `last_error` y se alerta.
No se pierde el evento porque vive en la misma transacción del cambio.

**Seguridad**: el payload no contiene datos personales ni contenido de
documentos; solo IDs, montos, fechas, estados y versiones. Los logs del
despachador registran `eventId`, `eventType` y `traceId`, nunca el payload
completo.

## 2. `GastoConfirmado` v1

**Origen**: `EjecucionGastos`, en la misma transacción que confirma el Gasto,
actualiza `rubros.ejecutado`, incrementa `convenios.version` e inserta la
auditoría.

**Disparador**: `POST /gastos/{gastoId}/confirmacion` o
`registrar_gasto` con `confirmar=true` y scope humano.

**Requisitos**: RF-06, RF-07, RF-11, RF-13, RF-14, RF-15, NFR-11.

### 2.1 Payload

| Campo | Tipo | Obligatorio | Descripción |
| :--- | :--- | :---: | :--- |
| `gastoId` | string uuid | Sí | Gasto confirmado. |
| `convenioId` | string uuid | Sí | Convenio ejecutado. |
| `rubroId` | string uuid | Sí | Rubro imputado. |
| `valor` | string decimal | Sí | Valor confirmado, COP 2 decimales. |
| `fechaSoporte` | string date | Sí | Fecha del Soporte. |
| `esAdministrativo` | boolean | Sí | Si cuenta contra el límite administrativo. |
| `confirmadoPor` | string uuid | Sí | Usuario humano que confirma. |
| `confirmadoAt` | string date-time | Sí | Instante de la Confirmación. |
| `versionConvenio` | integer | Sí | Nueva versión del Convenio tras el bloqueo optimista. |
| `saldoRubroResultante` | string decimal | Sí | Saldo disponible del Rubro después de la Confirmación. |
| `registroAuditoriaId` | string uuid | Sí | Registro de auditoría asociado. |

### 2.2 Ejemplo

```json
{
  "eventId": "9c0d1e2f-0000-0000-0000-000000000001",
  "eventType": "GastoConfirmado",
  "eventVersion": 1,
  "occurredAt": "2026-12-06T10:05:00Z",
  "aggregateType": "Gasto",
  "aggregateId": "4d5e6f70-0000-0000-0000-000000000001",
  "organizacionId": "1a2b3c4d-0000-0000-0000-000000000001",
  "requestId": "7f3c2b1a",
  "traceId": "4d2e1f0a",
  "payload": {
    "gastoId": "4d5e6f70-0000-0000-0000-000000000001",
    "convenioId": "2b3c4d5e-0000-0000-0000-000000000001",
    "rubroId": "3c4d5e6f-0000-0000-0000-000000000001",
    "valor": "500000.00",
    "fechaSoporte": "2026-11-15",
    "esAdministrativo": false,
    "confirmadoPor": "a1b2c3d4-0000-0000-0000-000000000001",
    "confirmadoAt": "2026-12-06T10:05:00Z",
    "versionConvenio": 4,
    "saldoRubroResultante": "59500000.00",
    "registroAuditoriaId": "6f708192-0000-0000-0000-000000000001"
  }
}
```

### 2.3 Consumidores

| Consumidor | Efecto | Idempotencia |
| :--- | :--- | :--- |
| `RendicionCuentas` | Actualiza la proyección de ejecución por Convenio/Rubro usada por el Informe de ejecución. | `(consumer='rendicion', eventId)` único. |
| `IdentidadAuditoria` | Anexa el registro `GastoConfirmado` si no se insertó en la misma transacción. | `(consumer='auditoria', eventId)` único. |
| `Notificaciones` | Fuera de alcance del prototipo; no se implementa. | N/A. |

**Nota**: la Confirmación ya escribe la auditoría en la misma transacción; el
consumidor de auditoría es idempotente y no duplica el registro.

**INV-GAS-02**: un Gasto Confirmado no se edita; si se anula, se publica el
cambio por la bitácora y la proyección de RendicionCuentas se recalcula al
generar el siguiente Informe. No se crea un evento `GastoAnulado` en el
prototipo para no inventar un contrato no requerido; la anulación se refleja en
`gastos.estado` y en la auditoría, y el Informe excluye los Anulados.

## 3. `PropuestaEmitida` v1

**Origen**: `AsistenciaIA`, cuando termina la extracción y crea una
`PropuestaExtraccion` inmutable.

**Disparador**: `POST /gastos` con extracción encolada o
`POST /gastos/{gastoId}/extraccion`.

**Requisitos**: RF-04, RF-05, RF-13, NFR-03, NFR-08.

### 3.1 Payload

| Campo | Tipo | Obligatorio | Descripción |
| :--- | :--- | :---: | :--- |
| `propuestaId` | string uuid | Sí | Propuesta emitida. |
| `gastoId` | string uuid | Sí | Gasto asociado. |
| `modelo` | string | Sí | Modelo usado (p. ej. `gemini-3.5-flash-lite`). |
| `versionPrompt` | string | Sí | Versión del prompt (p. ej. `extraccion@1.0.0`). |
| `campos` | array | Sí | Lista de `{campo, valor, confianza}` para proveedor, nit, fecha, valor e items. |
| `convenioPropuestoId` | string uuid \| null | No | Convenio sugerido. |
| `rubroPropuestoId` | string uuid \| null | No | Rubro sugerido. |
| `saldoResultante` | string decimal \| null | No | Saldo informativo; no descuenta nada. |
| `emitidaAt` | string date-time | Sí | Instante de emisión. |
| `registroAuditoriaId` | string uuid | Sí | Registro de la propuesta del agente. |

### 3.2 Ejemplo

```json
{
  "eventId": "0d1e2f30-0000-0000-0000-000000000001",
  "eventType": "PropuestaEmitida",
  "eventVersion": 1,
  "occurredAt": "2026-12-06T10:00:30Z",
  "aggregateType": "PropuestaExtraccion",
  "aggregateId": "5e6f7081-0000-0000-0000-000000000001",
  "organizacionId": "1a2b3c4d-0000-0000-0000-000000000001",
  "requestId": "7f3c2b1a",
  "traceId": "4d2e1f0a",
  "payload": {
    "propuestaId": "5e6f7081-0000-0000-0000-000000000001",
    "gastoId": "4d5e6f70-0000-0000-0000-000000000001",
    "modelo": "gemini-3.5-flash-lite",
    "versionPrompt": "extraccion@1.0.0",
    "campos": [
      {"campo": "proveedor", "valor": "Proveedor Demo SAS", "confianza": 0.96},
      {"campo": "nit", "valor": "9001234566", "confianza": 0.98},
      {"campo": "fecha", "valor": "2026-11-15", "confianza": 0.94},
      {"campo": "valor", "valor": "500000.00", "confianza": 0.99},
      {"campo": "items", "valor": ["Servicio de transporte"], "confianza": 0.91}
    ],
    "convenioPropuestoId": "2b3c4d5e-0000-0000-0000-000000000001",
    "rubroPropuestoId": "3c4d5e6f-0000-0000-0000-000000000001",
    "saldoResultante": "59500000.00",
    "emitidaAt": "2026-12-06T10:00:30Z",
    "registroAuditoriaId": "6f708192-0000-0000-0000-000000000002"
  }
}
```

### 3.3 Consumidores

| Consumidor | Efecto | Idempotencia |
| :--- | :--- | :--- |
| `IdentidadAuditoria` | Anexa la propuesta del agente con `actorTipo='Agente'` (RF-13). | `(consumer='auditoria', eventId)` único. |
| `EjecucionGastos` | Adjunta `propuestaId` al Gasto si aún no lo tiene; la propuesta no cambia el estado ni el saldo. | `(consumer='ejecucion', eventId)` único. |
| `AsistenciaIA` | Read model para la UI; no escribe saldo. | `(consumer='asistencia', eventId)` único. |

**INV-PRO-01**: la propuesta es inmutable y no tiene efecto hasta la
Confirmación humana. El evento solo notifica su emisión; no ejecuta
presupuesto.

## 4. Esquema de evolución

- `eventVersion` inicia en `1`. Los cambios incompatibles crean una versión
  nueva y un consumidor nuevo; los cambios aditivos (campos nuevos opcionales)
  no cambian la versión.
- Los consumidores ignoran campos desconocidos y validan los obligatorios.
- El `eventType` y `aggregateType` son estables.
- El payload se valida con Pydantic antes de publicar y antes de consumir.

## 5. Verificación

- Prueba de outbox: la Confirmación y el evento se escriben en la misma
  transacción; si la transacción falla, no hay evento.
- Prueba de entrega al menos una vez: el despachador se cae después de publicar
  y antes de marcar `published_at`; el consumidor no duplica efectos.
- Prueba de inmutabilidad: `PropuestaEmitida` no cambia el Saldo disponible.
- Prueba de auditoría: `PropuestaEmitida` aparece en la bitácora con
  `actorTipo='Agente'`.
- Prueba de contrato: los ejemplos de este documento validan contra los
  esquemas Pydantic de los eventos.
