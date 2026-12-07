# Contrato del servidor MCP `financia-mcp` (RF-12)

**Feature**: `007-prototipo-financia` | **Date**: 2026-12-06

**Alcance**: el servidor MCP expone exactamente **cinco** herramientas. Cada
herramienta llama a la API de FinancIA con el token del cliente y hereda sus
permisos e invariantes; el servidor MCP **no** tiene credenciales de base de
datos y **no** escribe directamente en PostgreSQL. El agente de IA solo puede
usar los scopes de propuesta y lectura; la confirmación exige un humano con
scope `gastos:write`.

**Fuente**: RF-12 de `docs/specs/sdd/requirements.yaml`; constitución III y
E2-03; `contracts/openapi.yaml`.

## 1. Convenciones comunes

| Tema | Regla |
| :--- | :--- |
| Transporte | MCP sobre stdio (desarrollo) o HTTP con autenticación bearer (despliegue). |
| Tenant | `organizacionId` se toma del claim `org` del token; **nunca** se acepta en la entrada de la herramienta. |
| Dinero | String decimal COP de 2 posiciones (`"500000.00"`); nunca número flotante. |
| Fechas | ISO `YYYY-MM-DD` para fechas de negocio; ISO 8601 con zona para marcas técnicas. |
| IDs | UUID en string. |
| Errores | Problem Details RFC 9457 con `codigo`, `request_id` y `trace_id`; el MCP los devuelve sin reformularlos. |
| Paginación | `page` ≥ 1 y `pageSize` entre 1 y 100. |
| Idempotencia | `idempotencyKey` opcional en las herramientas que mutan; se reenvía como `Idempotency-Key`. |
| Auditoría | Toda mutación genera un `registroAuditoriaId`; la propuesta del agente se registra con `actorTipo = "Agente"`. |
| Listado | `tools/list` devuelve exactamente las 5 herramientas de §3; no existe una sexta herramienta de confirmación. La descripción de cada herramienta incluye una línea `Permisos:` con los scopes requeridos. |

### 1.1 Scopes

| Scope | Permite | Quién lo tiene |
| :--- | :--- | :--- |
| `gastos:propose` | `registrar_gasto` con `confirmar=false` | Agente de IA y clientes de propuesta |
| `gastos:write` | `registrar_gasto` con `confirmar=true` (confirmación humana) | Tesorero humano |
| `gastos:read` | `listar_gastos` | Tesorero, director, agente |
| `fondos:read` | `consultar_saldo_rubro` | Tesorero, director, agente |
| `informes:generate` | `generar_informe` | Director, tesorero, agente (no confirma gastos) |
| `normativa:read` | `buscar_normativa` | Tesorero, director, agente |

El agente **no** recibe `gastos:write`. Si intenta `confirmar=true`, el
servidor MCP responde `403 SIN_PERMISO` y no llama a la API. Esto realiza la
constitución III ("la IA solo propone; la confirmación es humana") sin agregar
una sexta herramienta.

El API usa además scopes que no se exponen en las cinco herramientas MCP:
`fondos:write` (registrar Donante/Convenio), `informes:read` (consultar
Informes) y `auditoria:read` (consultar la bitácora). Cada operación de
`contracts/openapi.yaml` declara sus permisos en `x-permisos`.

## 2. Mapa herramienta → endpoint API

| Herramienta | Endpoint(s) API | RF/NFR |
| :--- | :--- | :--- |
| `registrar_gasto` | `POST /gastos`; si `confirmar=true`, `POST /gastos/{gastoId}/confirmacion`; opcionalmente `POST /gastos/{gastoId}/extraccion` | RF-03, RF-04, RF-06, RF-07, RF-12, RF-15 |
| `consultar_saldo_rubro` | `GET /convenios/{convenioId}/rubros/{rubroId}/saldo` | RF-05, RF-12 |
| `listar_gastos` | `GET /gastos` | RF-12 |
| `generar_informe` | `POST /convenios/{convenioId}/informes`; `GET /informes/{informeId}/pdf` | RF-11, RF-12 |
| `buscar_normativa` | `POST /consultas-normativas` | RF-08, RF-09, RF-10, RF-12 |

## 3. Herramientas

### 3.1 `registrar_gasto`

**Descripción**: registra un Gasto a partir de los datos y el Soporte. Por
defecto lo deja en estado `Propuesto` y dispara la extracción; con
`confirmar=true` y scope humano `gastos:write`, ejecuta la Confirmación con las
mismas invariantes de la API. El agente solo puede usar `confirmar=false`.

**Permisos**: `gastos:propose` para `confirmar=false`; `gastos:write` para
`confirmar=true`. El servidor MCP rechaza `confirmar=true` si el token no tiene
`gastos:write`.

**Entrada**:

| Campo | Tipo | Obligatorio | Restricción |
| :--- | :--- | :---: | :--- |
| `convenioId` | string uuid | Sí | Convenio del tenant. |
| `rubroId` | string uuid | No | Imputación sugerida; puede corregirse al confirmar. |
| `valor` | string decimal | Sí | COP no negativo, 2 decimales. |
| `fechaSoporte` | string date | Sí | Fecha del Soporte; se compara con la vigencia. |
| `proveedor` | object | Sí | `{ "nombre": string(200), "nit": string }`. |
| `esAdministrativo` | boolean | No | `false` por defecto. |
| `soporte` | object | Sí | `{ "nombreArchivo": string(255), "contentType": "application/pdf"\|"image/jpeg"\|"image/png", "contenidoBase64": string }`; ≤ 10.485.760 bytes. |
| `confirmar` | boolean | No | `false` por defecto; `true` exige scope `gastos:write`. |
| `idempotencyKey` | string(100) | No | Se reenvía como `Idempotency-Key`. |

**Salida**:

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `gastoId` | string uuid | Gasto creado. |
| `estado` | string | `Propuesto` o `Confirmado`. |
| `valor` | string decimal | Valor final del Gasto. |
| `fechaSoporte` | string date | Fecha del Soporte. |
| `propuesta` | object \| null | `PropuestaExtraccion` si la extracción terminó; `null` si está en proceso o no disponible. |
| `saldoRubro` | object \| null | `SaldoRubro` resultante si `confirmar=true`; `null` si queda Propuesto. |
| `registroAuditoriaId` | string uuid | Registro de la acción: el de la Confirmación si `confirmar=true`; el del registro del Gasto si queda Propuesto. |
| `aviso` | string \| null | Mensaje de degradación si la extracción no está disponible (NFR-06). |

**Errores**:

| Código | HTTP | Condición |
| :--- | :---: | :--- |
| `SOPORTE_INVALIDO` | 422 | Formato distinto de PDF/JPG/PNG o tamaño > 10 MB. |
| `FUERA_DE_VIGENCIA` | 422 | `fechaSoporte` fuera de la vigencia al confirmar. |
| `LIMITE_ADMINISTRATIVO` | 422 | Gasto administrativo supera el porcentaje pactado al confirmar. |
| `SOBRE_EJECUCION` | 409 | La confirmación dejaría el saldo del rubro negativo. |
| `GASTO_CONFIRMADO_INMUTABLE` | 409 | Se intenta modificar un Gasto ya confirmado. |
| `CONFLICTO_CONCURRENCIA` | 409 | El bloqueo optimista no pudo aplicarse tras los reintentos. |
| `SOLICITUD_INVALIDA` | 422 | Datos inválidos, NIT inválido o `rubroId` ajeno al Convenio. |
| `SIN_PERMISO` | 403 | `confirmar=true` sin scope `gastos:write`. |
| `LLM_NO_DISPONIBLE` | 503 | Extracción no disponible; el Gasto sigue Propuesto y se habilita el registro manual. |

**Semántica de confirmación**: si `confirmar=true` y la Confirmación falla por
una invariante, el Gasto permanece `Propuesto` y se devuelve el error; no se
borra el Gasto ni el Soporte. La operación es idempotente por
`idempotencyKey`.

**Ejemplo de entrada**:

```json
{
  "convenioId": "2b3c4d5e-0000-0000-0000-000000000001",
  "rubroId": "3c4d5e6f-0000-0000-0000-000000000001",
  "valor": "500000.00",
  "fechaSoporte": "2026-11-15",
  "proveedor": {
    "nombre": "Proveedor Demo SAS",
    "nit": "900.123.456-6"
  },
  "esAdministrativo": false,
  "soporte": {
    "nombreArchivo": "factura.pdf",
    "contentType": "application/pdf",
    "contenidoBase64": "JVBERi0xLjQK..."
  },
  "confirmar": false,
  "idempotencyKey": "demo-gasto-001"
}
```

**Ejemplo de salida**:

```json
{
  "gastoId": "4d5e6f70-0000-0000-0000-000000000001",
  "estado": "Propuesto",
  "valor": "500000.00",
  "fechaSoporte": "2026-11-15",
  "propuesta": {
    "id": "5e6f7081-0000-0000-0000-000000000001",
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
    "saldoResultante": "5500000.00",
    "emitidaAt": "2026-12-06T10:00:00Z"
  },
  "saldoRubro": null,
  "registroAuditoriaId": "6f708192-0000-0000-0000-000000000001",
  "aviso": null
}
```

### 3.2 `consultar_saldo_rubro`

**Descripción**: devuelve el tope, lo ejecutado y el Saldo disponible de un
Rubro, más el límite administrativo y la vigencia del Convenio.

**Permisos**: `fondos:read`.

**Entrada**:

| Campo | Tipo | Obligatorio | Restricción |
| :--- | :--- | :---: | :--- |
| `convenioId` | string uuid | Sí | Convenio del tenant. |
| `rubroId` | string uuid | Sí | Rubro que pertenece al Convenio. |

**Salida**:

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `convenioId` | string uuid | Convenio consultado. |
| `rubroId` | string uuid | Rubro consultado. |
| `codigo` | string | Código del Rubro. |
| `nombre` | string | Nombre del Rubro. |
| `tope` | string decimal | Tope de rubro. |
| `ejecutado` | string decimal | Ejecución acumulada. |
| `saldoDisponible` | string decimal | `tope - ejecutado`. |
| `ejecutadoAdministrativo` | string decimal | Ejecución administrativa acumulada. |
| `limiteAdministrativo` | string decimal | `monto × porcentajeAdministrativo`. |
| `vigenciaInicio` | string date | Inicio de vigencia. |
| `vigenciaFin` | string date | Fin de vigencia. |
| `version` | integer | Versión del Convenio para bloqueo optimista. |

**Errores**: `NO_ENCONTRADO` 404 si el Convenio o el Rubro no existen en el
tenant; `SIN_PERMISO` 403.

**Ejemplo de salida**:

```json
{
  "convenioId": "2b3c4d5e-0000-0000-0000-000000000001",
  "rubroId": "3c4d5e6f-0000-0000-0000-000000000001",
  "codigo": "MAT",
  "nombre": "Materiales",
  "tope": "60000000.00",
  "ejecutado": "500000.00",
  "saldoDisponible": "59500000.00",
  "ejecutadoAdministrativo": "0.00",
  "limiteAdministrativo": "10000000.00",
  "vigenciaInicio": "2026-01-01",
  "vigenciaFin": "2026-12-31",
  "version": 3
}
```

### 3.3 `listar_gastos`

**Descripción**: lista los Gastos del tenant con filtros por Convenio, Rubro,
estado y rango de fechas de Soporte.

**Permisos**: `gastos:read`.

**Entrada**:

| Campo | Tipo | Obligatorio | Restricción |
| :--- | :--- | :---: | :--- |
| `convenioId` | string uuid | No | Filtro. |
| `rubroId` | string uuid | No | Filtro. |
| `estado` | string | No | `Propuesto`, `Confirmado` o `Anulado`. |
| `desde` | string date | No | Fecha de Soporte mínima. |
| `hasta` | string date | No | Fecha de Soporte máxima. |
| `page` | integer | No | ≥ 1, por defecto 1. |
| `pageSize` | integer | No | 1..100, por defecto 20. |

**Salida**:

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `items` | array | Lista de `Gasto` con `soporte` y `propuesta` (si existe). |
| `page` | integer | Página actual. |
| `pageSize` | integer | Tamaño de página. |
| `total` | integer | Total de Gastos que cumplen el filtro. |

**Errores**: `SOLICITUD_INVALIDA` 422 para filtros inválidos; `SIN_PERMISO`
403.

### 3.4 `generar_informe`

**Descripción**: genera el Informe de ejecución de un Convenio a una Fecha de
corte y devuelve el PDF en base64 junto con el detalle de líneas y saldos.

**Permisos**: `informes:generate`.

**Entrada**:

| Campo | Tipo | Obligatorio | Restricción |
| :--- | :--- | :---: | :--- |
| `convenioId` | string uuid | Sí | Convenio del tenant. |
| `fechaCorte` | string date | Sí | Fecha de corte del informe. |
| `idempotencyKey` | string(100) | No | Evita duplicar el informe. |

**Salida**:

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `informeId` | string uuid | Informe emitido. |
| `convenioId` | string uuid | Convenio. |
| `fechaCorte` | string date | Fecha de corte. |
| `total` | string decimal | Suma exacta de las líneas. |
| `lineas` | array | `LineaInforme` de Gastos Confirmados hasta la fecha de corte; excluye Anulados. |
| `saldos` | array | `SaldoRubro` calculado a la fecha de corte. |
| `hashPdf` | string | SHA-256 del PDF. |
| `pdfBase64` | string | PDF inmutable codificado en base64. |
| `registroAuditoriaId` | string uuid | Registro de la emisión. |

**Errores**: `NO_ENCONTRADO` 404 si el Convenio no existe en el tenant;
`SOLICITUD_INVALIDA` 422 si la fecha de corte es inválida; `SIN_PERMISO` 403.

### 3.5 `buscar_normativa`

**Descripción**: responde una Consulta normativa con RAG y Citas verificables,
o `SinFundamento` si ningún Fragmento supera el umbral de relevancia de 0,75.

**Permisos**: `normativa:read`.

**Entrada**:

| Campo | Tipo | Obligatorio | Restricción |
| :--- | :--- | :---: | :--- |
| `pregunta` | string | Sí | 1..1000 caracteres. |

**Salida**:

| Campo | Tipo | Descripción |
| :--- | :--- | :--- |
| `consultaId` | string uuid | Consulta registrada. |
| `estadoRespuesta` | string | `Fundamentada` o `SinFundamento`. |
| `respuesta` | string \| null | Texto de la respuesta; sin conclusión normativa si es `SinFundamento`. |
| `umbralRelevancia` | number | `0.75`. |
| `mejorPuntaje` | number \| null | Mejor puntaje de los Fragmentos recuperados. |
| `citas` | array | `Cita` con documento, versión, artículo o sección, fragmento y puntaje. |
| `modelo` | string | Modelo usado. |
| `registroAuditoriaId` | string uuid | Registro de la consulta. |

**Errores**: `LLM_NO_DISPONIBLE` 503 si el proveedor de embeddings/LLM no está
disponible; `SOLICITUD_INVALIDA` 422 si la pregunta está vacía; `SIN_PERMISO`
403.

**Ejemplo de salida SinFundamento**:

```json
{
  "consultaId": "7a8b9c0d-0000-0000-0000-000000000001",
  "estadoRespuesta": "SinFundamento",
  "respuesta": "Sin fundamento en el corpus normativo disponible.",
  "umbralRelevancia": 0.75,
  "mejorPuntaje": 0.6,
  "citas": [],
  "modelo": "gemini-3.5-flash-lite",
  "registroAuditoriaId": "8b9c0d1e-0000-0000-0000-000000000001"
}
```

## 4. Matriz de permisos y garantías

| Herramienta | Agente (`gastos:propose`) | Humano tesorero (`gastos:write`) | Director | Invariantes que hereda |
| :--- | :---: | :---: | :---: | :--- |
| `registrar_gasto` (`confirmar=false`) | Sí | Sí | No | `SOPORTE_INVALIDO`, aislamiento por organización. |
| `registrar_gasto` (`confirmar=true`) | **No** (403) | Sí | No | `SOBRE_EJECUCION`, `FUERA_DE_VIGENCIA`, `LIMITE_ADMINISTRATIVO`, `GASTO_CONFIRMADO_INMUTABLE`, NFR-11. |
| `consultar_saldo_rubro` | Sí | Sí | Sí | Aislamiento por organización. |
| `listar_gastos` | Sí | Sí | Sí | Aislamiento por organización. |
| `generar_informe` | Sí | Sí | Sí | `INV-INF-01`, aislamiento por organización. |
| `buscar_normativa` | Sí | Sí | Sí | `INV-NOR-01`, `INV-DOC-01`. |

**RF-12**: las cinco herramientas usan los mismos endpoints, permisos e
invariantes que la API. Una confirmación que sobre-ejecuta un Rubro devuelve
`SOBRE_EJECUCION` y deja el Saldo disponible intacto, igual que la API.

## 5. Contrato de errores MCP

Toda herramienta devuelve, en caso de error, un contenido estructurado con el
mismo `Problem` de la API:

```json
{
  "isError": true,
  "content": [
    {
      "type": "text",
      "text": "{\"type\":\"https://financia.example/problems/sobre-ejecucion\",\"title\":\"Sobre-ejecución\",\"status\":409,\"detail\":\"El gasto dejaría el saldo del rubro por debajo de cero (INV-CON-02).\",\"instance\":\"/api/v1/gastos/4d5e6f70-0000-0000-0000-000000000001/confirmacion\",\"codigo\":\"SOBRE_EJECUCION\",\"request_id\":\"7f3c2b1a\",\"trace_id\":\"4d2e1f0a\"}"
    }
  ]
}
```

El servidor MCP no reinterpreta ni suaviza el error: el cliente recibe el
mismo `codigo` y el mismo `status` que la API.

## 6. Verificación del contrato

- `tools/list` devuelve exactamente 5 nombres y ninguno es de confirmación
  directa.
- Una prueba de contrato compara los esquemas de entrada/salida de cada
  herramienta con `contracts/openapi.yaml`.
- Una prueba de permisos verifica que el token del agente no puede
  `confirmar=true` y que el humano sí, con las mismas invariantes.
- Una prueba de aislamiento verifica 0 fugas en 100 intentos entre
  organizaciones (NFR-10).
