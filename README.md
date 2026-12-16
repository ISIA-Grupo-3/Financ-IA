# FinancIA — prototipo funcional (Entregable 3)

[![CI — grader determinista](https://github.com/ISIA-Grupo-3/Financ-IA/actions/workflows/ci.yml/badge.svg?branch=entregable-3)](https://github.com/ISIA-Grupo-3/Financ-IA/actions/workflows/ci.yml)

FinancIA es una plataforma para que una ESAL ejecute fondos restringidos con
trazabilidad: registra Donantes y Convenios con Rubros y Topes, recibe Soportes,
propone una extracción e imputación con IA, exige Confirmación humana y bloquea
la sobre-ejecución, deja una bitácora de solo anexado y emite un Informe de
ejecución en PDF. La IA solo propone: no confirma, no escribe en la base y no
sustituye la decisión humana. El prototipo es un monolito modular de seis
bounded contexts sobre FastAPI, PostgreSQL 16 + pgvector, React 18/Vite y un
servidor MCP propio.

**Rama:** [`entregable-2`](https://github.com/ISIA-Grupo-3/Financ-IA/tree/entregable-2)
· **Especificación:** [`specs/007-prototipo-financia/`](specs/007-prototipo-financia/)
· **Decisiones:** [`docs/e2/DECISIONES.md`](docs/e2/DECISIONES.md)

| Bounded context | Responsabilidad en el prototipo |
| :--- | :--- |
| **GestionFondos** | Donante, Convenio, Rubro, Topes, Saldo disponible y límite administrativo. |
| **EjecucionGastos** | Gasto, Soporte, Imputación, Confirmación, anulación y bloqueo de sobre-ejecución. |
| **AsistenciaIA** | Extracción del Soporte, Propuesta de imputación, Confianza por campo y flujo que solo propone. |
| **AsesoriaNormativa** | Corpus versionado, Fragmentos, recuperación RAG, Citas verificables y SinFundamento. |
| **RendicionCuentas** | Informe de ejecución por Convenio y Fecha de corte, líneas, saldos y PDF inmutable. |
| **IdentidadAuditoria** | Organización, usuario y bitácora de solo anexado (`RF-13`). |

---

## 1. Requisitos previos

| Herramienta | Versión comprobada | Cuándo se necesita |
| :--- | :--- | :--- |
| **Docker Desktop** con Compose v2 | Docker `29.10.1`, Compose `v5.8.1` | Siempre. Es la vía recomendada. |
| **Git** | Cualquier versión reciente | Para clonar el repositorio. |
| **Node.js 20 + npm** | No instalado en el equipo de verificación; `npm test` se ejecutó con `node:20-alpine` | Solo para `npm test`, `npm run build` o el inspector MCP. |
| **Python 3.12+ y uv** | `uv 0.13.13`; el equipo local usa Python `3.13.7` y la imagen Docker `python:3.12-slim` | Solo para correr sin contenedores o ejecutar `pytest` en el host. |

En Windows se usa **PowerShell**. Los comandos que cambian entre PowerShell y
bash se muestran en ambos formatos. `curl.exe` viene incluido en Windows 10/11;
en bash se usa `curl` y, para los ejemplos alternativos, `jq`.

---

## 2. Arranque en 3 comandos

Desde la raíz del repositorio:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Abre **http://localhost:5173** (la SPA) y **http://localhost:8000/docs**
(OpenAPI). En bash:

```bash
cp .env.example .env
docker compose up --build
```

`docker compose up` queda en primer plano. Si prefieres liberar la terminal,
usa `docker compose up -d --build` y consulta el estado con `docker compose ps`.

En el primer arranque se ejecuta el servicio de un solo uso **`init`**: espera a
PostgreSQL, crea el esquema, aplica el seed reproducible e ingesta el corpus
normativo. Cuando termina, arrancan `api`, `mcp` y `web`. Espera a ver
`init-1 Exited (0)` y los otros servicios en `healthy`:

```powershell
docker compose ps
docker compose logs init --tail 20
```

| Servicio | Puerto en el host | Para qué |
| :--- | ---: | :--- |
| **api** | **8000** | FastAPI: `/health`, `/ready`, `/api/v1/*`, `/docs`. |
| **mcp** | **8001** | Servidor MCP en `http://localhost:8001/mcp` (Streamable HTTP). |
| **web** | **5173** | SPA React servida por nginx; proxya `/api` hacia `api:8000`. |
| **db** | **5432** | PostgreSQL 16 con pgvector; usuario/base `financia`. |

El puerto de la SPA se puede cambiar con `WEB_PORT` en `.env`. Los puertos
8000, 8001 y 5432 están fijados en `docker-compose.yml`.

---

## 3. Variables de entorno

Copia `.env.example` a `.env`. **Nunca** se versiona `.env`: está en
`.gitignore` y en `.dockerignore`; solo `.env.example` se publica. No escribas
claves reales en `.env.example` ni en ningún archivo del repositorio.

| Variable | ¿Obligatoria? | Valor por defecto en `.env.example` | Efecto |
| :--- | :--- | :--- | :--- |
| `DATABASE_URL` | Sí | `postgresql+asyncpg://financia:change-me-local@db:5432/financia` | Conexión async a PostgreSQL. Debe usar el driver `postgresql+asyncpg://`. |
| `POSTGRES_DB` | Sí (Compose) | `financia` | Base que crea el contenedor `db`. |
| `POSTGRES_USER` | Sí (Compose) | `financia` | Usuario de PostgreSQL. |
| `POSTGRES_PASSWORD` | Sí (Compose) | `change-me-local` | Contraseña local; cámbiala si expones el puerto. |
| `FINANCIA_SERVICE_TOKEN` | Sí | `change-me-service-token` | Token de servicio que usa MCP contra la API. Cámbialo en local. |
| `GEMINI_API_KEY` | No | vacía | Clave de Google AI Studio. **Si falta o está vacía, la aplicación arranca con `LLM_MODE=simulated` y `EMBEDDING_MODE=simulated`**: no hay red, no hay cuota y el corpus se recupera por léxico. |
| `GEMINI_MODEL` | No | `gemini-3.5-flash-lite` | Modelo de Google AI Studio. |
| `LLM_MODE` | No | `gemini` | `gemini` o `simulated`. Sin clave se fuerza `simulated`. |
| `EMBEDDING_MODE` | No | `gemini` | `gemini` o `simulated`. Sin clave se fuerza `simulated`. |
| `EMBEDDING_MODEL` | No | `gemini-embedding-001` | Modelo de embeddings. |
| `EMBEDDING_DIMENSIONS` | No | `768` | Solo se acepta `768` (columna `vector(768)`). |
| `LLM_TIMEOUT_SECONDS` | No | `12` | Timeout de la llamada al proveedor. |
| `LLM_CACHE_DIR` | No | `.cache/llm` | Caché local de extracciones; no se versiona. |
| `LLM_EVIDENCE_PATH` | No | `evidence/e2/llm-calls.jsonl` | Registro de llamadas al LLM (sin contenido de documentos). |
| `LOG_LEVEL` | No | `INFO` | `CRITICAL`, `ERROR`, `WARNING`, `INFO` o `DEBUG`. |
| `RAG_UMBRAL` | No | `0.75` | Solo se acepta exactamente `0.75` (`INV-NOR-01`). |
| `API_BASE_URL` | No | `http://api:8000` | URL que usa el contenedor MCP para llamar a la API. En local: `http://127.0.0.1:8000`. |
| `MCP_HOST` / `MCP_PORT` | No | `0.0.0.0` / `8001` | Escucha del servidor MCP. |
| `MCP_TRANSPORT` | No | `streamable-http` | `streamable-http` o `stdio`. |
| `MCP_ORGANIZACION_ID` / `MCP_USUARIO_ID` | No | vacías | Identidad por defecto para clientes **stdio**; en HTTP se envían las cabeceras. |
| `MCP_ROL` / `MCP_ACTOR_TIPO` / `MCP_SCOPES` | No | `tesorero` / `Agente` / scopes de agente | Identidad y permisos por defecto de MCP. |
| `WEB_PORT` | No | `5173` | Puerto publicado de la SPA en Docker. |

**Si `GEMINI_API_KEY` está vacía** el sistema arranca en modo simulado: la
extracción es determinista y las respuestas normativas son extractivas; la
ingesta guarda Fragmentos sin vector y la consulta degrada a búsqueda léxica,
con el mismo umbral `0.75`. Es el modo recomendado para la demostración sin
cuota. El modo simulado no es un fallback de producción.

Para forzarlo con una clave presente, edita `.env`:

```dotenv
LLM_MODE=simulated
EMBEDDING_MODE=simulated
```

y reinicia: `docker compose up -d --build`.

---

## 4. Datos sembrados y autenticación

`scripts/seed.py` es idempotente y usa identificadores fijos. El servicio `init`
lo ejecuta en cada arranque; si la organización ya existe, no duplica nada.

| Entidad | Identificador / valor |
| :--- | :--- |
| Organización | `11111111-1111-1111-1111-111111111111` — Fundación Semilla Digital |
| Usuario | `22222222-2222-2222-2222-222222222222` — Tesorera Demo (`tesorera@semilla.example`, rol `tesorero`) |
| Donante 1 | `33333333-3333-3333-3333-333333333333` — Fundación Aliada Uno, NIT `9001234566` |
| Donante 2 | `44444444-4444-4444-4444-444444444444` — Cooperación Internacional Dos |
| Convenio vigente | `55555555-5555-5555-5555-555555555555` — Convenio Semilla 2026, COP 100.000.000,00 |
| Rubros del Convenio vigente | `77777777-7777-7777-7777-777777777777` (MAT, 60.000.000,00) y `88888888-8888-8888-8888-888888888888` (TRA, 40.000.000,00) |
| Convenio vencido | `66666666-6666-6666-6666-666666666666` — para demostrar `FUERA_DE_VIGENCIA` |
| Gasto confirmado de ejemplo | `bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb` — COP 1.500.000,00 en MAT |

La API de demostración autentica por cabeceras, no por JWT:

| Cabecera | ¿Obligatoria? | Valor de ejemplo | Efecto |
| :--- | :--- | :--- | :--- |
| `X-Organizacion-Id` | Sí | `11111111-1111-1111-1111-111111111111` | Tenant de todas las consultas. |
| `X-User-Id` | Sí | `22222222-2222-2222-2222-222222222222` | Usuario que queda en la auditoría. |
| `X-Rol` | No | `tesorero` | `tesorero`, `director` o `admin`; por defecto `tesorero`. |
| `X-Scopes` | No | — | Si se omite, un humano recibe todos los scopes humanos; un agente, solo los de propuesta/lectura. |
| `X-Actor-Tipo` | No | `Humano` | `Humano`, `Agente` o `Sistema`; por defecto `Humano`. |
| `Authorization` | Solo MCP | `Bearer <FINANCIA_SERVICE_TOKEN>` | El token de servicio fuerza `Agente` y **nunca** concede `gastos:write`. |

El servidor MCP se identifica con el token de servicio y además necesita
`X-Organizacion-Id` y `X-User-Id`. La SPA guarda la identidad de demostración en
`localStorage`; el botón **«Identidad de demostración»** permite cambiarla sin
editar código. Los valores iniciales son los de la tabla anterior.

> El token de servicio está en `.env`. No lo pegues en capturas, logs ni
> commits. En el prototipo la confianza es de cabeceras: cualquiera que las
> envíe actúa como ese usuario. En producción se sustituirá por JWT y RLS.

---

## 5. Recorrido de demostración de 10 pasos

Duración estimada: **10–15 minutos** sin clave (modo simulado) o **15–20** con
Gemini real. El recorrido crea un Convenio nuevo para no depender de datos de
pruebas anteriores.

Abre PowerShell en la raíz del repositorio y ejecuta este bloque de preparación.
Los pasos siguientes usan las variables que crea.

```powershell
$API = "http://localhost:8000/api/v1"
$ORG = "11111111-1111-1111-1111-111111111111"
$USU = "22222222-2222-2222-2222-222222222222"
$H = @{ "X-Organizacion-Id" = $ORG; "X-User-Id" = $USU; "X-Rol" = "tesorero" }
$SUFIJO = Get-Date -Format "yyyyMMddHHmmss"
$ANIO = (Get-Date).Year

function Post-Json($Ruta, $Cuerpo) {
  $json = $Cuerpo | ConvertTo-Json -Depth 10
  $bytes = [Text.Encoding]::UTF8.GetBytes($json)
  Invoke-RestMethod -Method Post -Uri "$API$Ruta" -Headers $H `
    -ContentType "application/json; charset=utf-8" -Body $bytes
}
function Post-Idem($Ruta, $Cuerpo, $Clave) {
  $headers = $H.Clone(); $headers["Idempotency-Key"] = $Clave
  $json = $Cuerpo | ConvertTo-Json -Depth 10
  $bytes = [Text.Encoding]::UTF8.GetBytes($json)
  Invoke-RestMethod -Method Post -Uri "$API$Ruta" -Headers $headers `
    -ContentType "application/json; charset=utf-8" -Body $bytes
}
```

### Paso 1. Crear el Convenio con Rubros y Topes

```powershell
$convObj = Post-Json "/convenios" @{
  donanteId     = "33333333-3333-3333-3333-333333333333"
  nombre        = "Convenio README $SUFIJO"
  monto         = "100000000.00"
  vigenciaInicio = "$ANIO-01-01"
  vigenciaFin    = "$ANIO-12-31"
  rubros = @(
    @{ codigo = "MAT"; nombre = "Materiales"; tope = "60000000.00" },
    @{ codigo = "TRA"; nombre = "Transporte"; tope = "40000000.00" }
  )
}
$CONVENIO = $convObj.id
$RUBRO_MAT = ($convObj.rubros | Where-Object codigo -eq "MAT").id
$RUBRO_TRA = ($convObj.rubros | Where-Object codigo -eq "TRA").id
$convObj | Select-Object id, monto, porcentajeAdministrativo, limiteAdministrativo | ConvertTo-Json
```

**Esperado:** `201`, `porcentajeAdministrativo: 0.1`,
`limiteAdministrativo: 10000000.00` y dos Rubros con Saldo igual a su Tope.

### Paso 2. Cargar un Soporte y crear el Gasto Propuesto

```powershell
$gastoObj = (curl.exe -s -X POST "$API/gastos" `
  -H "X-Organizacion-Id: $ORG" -H "X-User-Id: $USU" `
  -H "Idempotency-Key: readme-gasto-$SUFIJO" `
  -F "soporte=@tests/fixtures/soportes/factura-materiales.pdf;type=application/pdf" `
  -F "convenioId=$CONVENIO" -F "rubroId=$RUBRO_MAT" `
  -F "valor=500000.00" -F "fechaSoporte=$ANIO-11-15" `
  -F "proveedorNombre=Proveedor Demo SAS" -F "proveedorNit=900.123.456-6" `
  -F "esAdministrativo=false") | ConvertFrom-Json
$GASTO = $gastoObj.id
$gastoObj | Select-Object id, estado, valor, @{n="soporte";e={$_.soporte.contentType}} | ConvertTo-Json
```

**Esperado:** `201`, `estado: "Propuesto"`, `soporte.contentType:
"application/pdf"` y el Saldo del Rubro **sin cambios**.

### Paso 3. Ver la Propuesta de extracción con Confianza

```powershell
$propuesta = Invoke-RestMethod -Method Post -Uri "$API/gastos/$GASTO/propuesta" -Headers $H
$propuesta | Select-Object modelo, versionPrompt, rubroCodigo, saldoResultante | ConvertTo-Json
$propuesta.campos | Select-Object campo, valor, confianza | ConvertTo-Json
```

**Esperado:** cinco campos (`proveedor`, `nit`, `fecha`, `valor`, `items`) con
`confianza` entre `0` y `1`. En modo simulado los valores son deterministas
(por ejemplo `0.96`, `0.98`, `0.93`, `0.99`, `0.91`). La Propuesta es inmutable
y el Saldo sigue intacto.

### Paso 4. Confirmar el Gasto (decisión humana)

```powershell
$confirmado = Post-Idem "/gastos/$GASTO/confirmacion" `
  @{ rubroId = $RUBRO_MAT } "readme-confirm-$SUFIJO"
$confirmado | Select-Object estado, valor, registroAuditoriaId | ConvertTo-Json
$confirmado.saldoRubro | Select-Object tope, ejecutado, saldoDisponible | ConvertTo-Json
```

**Esperado:** `estado: "Confirmado"` y `saldoDisponible: "59500000.00"`
(60.000.000 − 500.000). Repetir con la misma `Idempotency-Key` devuelve la
misma respuesta sin duplicar el Gasto.

### Paso 5. Provocar `SOBRE_EJECUCION`

```powershell
$gastoSobre = (curl.exe -s -X POST "$API/gastos" `
  -H "X-Organizacion-Id: $ORG" -H "X-User-Id: $USU" `
  -H "Idempotency-Key: readme-sobre-$SUFIJO" `
  -F "soporte=@tests/fixtures/soportes/factura-materiales.pdf;type=application/pdf" `
  -F "convenioId=$CONVENIO" -F "rubroId=$RUBRO_MAT" `
  -F "valor=99999999.99" -F "fechaSoporte=$ANIO-11-15" `
  -F "proveedorNombre=Proveedor Demo SAS" -F "proveedorNit=900.123.456-6") |
  ConvertFrom-Json
try {
  Post-Idem "/gastos/$($gastoSobre.id)/confirmacion" `
    @{ rubroId = $RUBRO_MAT } "readme-sobre-confirm-$SUFIJO" | Out-Null
  "ERROR: la confirmación no fue bloqueada"
} catch {
  $problema = $_.ErrorDetails.Message | ConvertFrom-Json
  $problema | Select-Object status, codigo, detail | ConvertTo-Json
}
(Invoke-RestMethod "$API/gastos/$($gastoSobre.id)" -Headers $H).estado
```

**Esperado:** `status: 409`, `codigo: "SOBRE_EJECUCION"`, el Gasto sigue
`Propuesto` y el Saldo no cambia.

### Paso 6. Consultar la norma y obtener una Cita

```powershell
$consulta = Post-Json "/consultas-normativas" @{
  pregunta = "¿Dónde deben registrarse las entidades que pretenden ser calificadas en el régimen tributario especial?"
}
$consulta | Select-Object estadoRespuesta, mejorPuntaje, umbralRelevancia, modelo | ConvertTo-Json
$consulta.citas | Select-Object tituloDocumento, versionDocumento, articulo, puntaje | ConvertTo-Json
```

**Esperado:** `estadoRespuesta: "Fundamentada"`, `mejorPuntaje > 0.75` y al
menos una Cita con documento, versión, artículo y fragmento.

### Paso 7. Preguntar algo fuera del corpus

```powershell
$sin = Post-Json "/consultas-normativas" @{
  pregunta = "¿Puedo deducir una multa de tránsito?"
}
$sin | Select-Object estadoRespuesta, mejorPuntaje | ConvertTo-Json
$sin.citas.Count
```

**Esperado:** `estadoRespuesta: "SinFundamento"`, sin conclusión normativa y
`citas.Count = 0`. Si el mejor puntaje es exactamente `0.75`, tampoco
fundamenta: el umbral se supera estrictamente (`INV-NOR-01`).

### Paso 8. Generar el Informe de ejecución en PDF

```powershell
$informe = Post-Idem "/convenios/$CONVENIO/informes" `
  @{ fechaCorte = "$ANIO-12-31" } "readme-informe-$SUFIJO"
$informe | Select-Object id, total, estado, pdfUrl | ConvertTo-Json
$pdf = "$env:TEMP\financia-informe-$SUFIJO.pdf"
curl.exe -s "$API/informes/$($informe.id)/pdf" `
  -H "X-Organizacion-Id: $ORG" -H "X-User-Id: $USU" -o $pdf
$bytes = [IO.File]::ReadAllBytes($pdf)
[Text.Encoding]::ASCII.GetString($bytes[0..3])
```

**Esperado:** `total: "500000.00"` (solo el Gasto Confirmado), `estado:
"Emitido"` y los primeros cuatro bytes del PDF: `%PDF`.

### Paso 9. Usar una herramienta MCP (`registrar_gasto`)

```powershell
$b64 = [Convert]::ToBase64String(
  [IO.File]::ReadAllBytes("tests/fixtures/soportes/factura-transporte.jpg")
)
$mcpArgs = @{
  convenioId = $CONVENIO
  rubroId = $RUBRO_TRA
  valor = "250000.00"
  fechaSoporte = "$ANIO-11-15"
  proveedor = @{ nombre = "Proveedor MCP"; nit = "9001234566" }
  soporte = @{
    nombreArchivo = "factura-mcp.jpg"
    contentType = "image/jpeg"
    contenidoBase64 = $b64
  }
  confirmar = $false
  idempotencyKey = "readme-mcp-$SUFIJO"
} | ConvertTo-Json -Compress -Depth 6
$mcpArgs | docker compose exec -T mcp sh -c "cat > /tmp/mcp-args.json"
$mcp = docker compose exec -T mcp sh -c `
  'python -m financia_mcp.cli --token "$FINANCIA_SERVICE_TOKEN" --org 11111111-1111-1111-1111-111111111111 --user 22222222-2222-2222-2222-222222222222 call registrar_gasto --args-file /tmp/mcp-args.json' |
  ConvertFrom-Json
$gastoMCP = $mcp.structuredContent.gastoId
$mcp.structuredContent | Select-Object gastoId, estado, aviso,
  @{n="propuestaModelo";e={$_.propuesta.modelo}} | ConvertTo-Json
```

**Esperado:** `estado: "Propuesto"`, una Propuesta con Confianza y un Gasto
nuevo. El agente **no** puede confirmar: si se envía `confirmar=true`, la
respuesta es `403 SIN_PERMISO` y el Gasto sigue Propuesto.

### Paso 10. Ver la auditoría

```powershell
$auditoria = Invoke-RestMethod `
  -Uri "$API/auditoria?entidad=Gasto&entidadId=$GASTO" -Headers $H
$auditoria.items | Select-Object accion, actorTipo, usuarioId, ocurridoAt | ConvertTo-Json
$auditoriaMCP = Invoke-RestMethod `
  -Uri "$API/auditoria?entidad=Gasto&entidadId=$gastoMCP" -Headers $H
$auditoriaMCP.items | Select-Object accion, actorTipo, usuarioId | ConvertTo-Json
$propuestas = Invoke-RestMethod `
  -Uri "$API/auditoria?entidad=PropuestaExtraccion&pageSize=20" -Headers $H
$propuestas.items | Where-Object { $_.cambios.gastoId -eq $gastoMCP } |
  Select-Object accion, actorTipo, usuarioId | ConvertTo-Json
```

**Esperado:** en `$GASTO` aparecen `registrar_gasto` y `confirmar_gasto` con
`actorTipo: "Humano"`. En `$gastoMCP` aparece `registrar_gasto` con
`actorTipo: "Agente"`, y la consulta de `PropuestaExtraccion` muestra
`proponer_imputacion` con `actorTipo: "Agente"` para ese Gasto. La bitácora es
de solo anexado: `PUT` o `DELETE` sobre `/auditoria/{id}` devuelve `405`.

### Equivalente en bash

Los mismos pasos con `curl` y `jq` (requiere `jq`). El bloque es autocontenido:

```bash
API=http://localhost:8000/api/v1
ORG=11111111-1111-1111-1111-111111111111
USU=22222222-2222-2222-2222-222222222222
H=(-H "X-Organizacion-Id: $ORG" -H "X-User-Id: $USU" -H "X-Rol: tesorero")
SUFIJO=$(date +%Y%m%d%H%M%S); ANIO=$(date +%Y)
post() { curl -s -X POST "$API$1" "${H[@]}" -H 'Content-Type: application/json' -d "$2"; }

CONVENIO_JSON=$(post /convenios "{\"donanteId\":\"33333333-3333-3333-3333-333333333333\",\"nombre\":\"Convenio README $SUFIJO\",\"monto\":\"100000000.00\",\"vigenciaInicio\":\"$ANIO-01-01\",\"vigenciaFin\":\"$ANIO-12-31\",\"rubros\":[{\"codigo\":\"MAT\",\"nombre\":\"Materiales\",\"tope\":\"60000000.00\"},{\"codigo\":\"TRA\",\"nombre\":\"Transporte\",\"tope\":\"40000000.00\"}]}")
CONVENIO=$(echo "$CONVENIO_JSON" | jq -r .id)
RUBRO_MAT=$(echo "$CONVENIO_JSON" | jq -r '.rubros[] | select(.codigo=="MAT") | .id')
RUBRO_TRA=$(echo "$CONVENIO_JSON" | jq -r '.rubros[] | select(.codigo=="TRA") | .id')

GASTO_JSON=$(curl -s -X POST "$API/gastos" "${H[@]}" -H "Idempotency-Key: readme-gasto-$SUFIJO" \
  -F "soporte=@tests/fixtures/soportes/factura-materiales.pdf;type=application/pdf" \
  -F "convenioId=$CONVENIO" -F "rubroId=$RUBRO_MAT" -F "valor=500000.00" \
  -F "fechaSoporte=$ANIO-11-15" -F "proveedorNombre=Proveedor Demo SAS" \
  -F "proveedorNit=900.123.456-6")
GASTO=$(echo "$GASTO_JSON" | jq -r .id)

curl -s -X POST "$API/gastos/$GASTO/propuesta" "${H[@]}" |
  jq '{modelo, rubroCodigo, saldoResultante, campos: [.campos[] | {campo, confianza}]}'
curl -s -X POST "$API/gastos/$GASTO/confirmacion" "${H[@]}" \
  -H "Idempotency-Key: readme-confirm-$SUFIJO" -H 'Content-Type: application/json' \
  -d "{\"rubroId\":\"$RUBRO_MAT\"}" | jq '{estado, saldo: .saldoRubro.saldoDisponible}'

SOBRE=$(curl -s -X POST "$API/gastos" "${H[@]}" -H "Idempotency-Key: readme-sobre-$SUFIJO" \
  -F "soporte=@tests/fixtures/soportes/factura-materiales.pdf;type=application/pdf" \
  -F "convenioId=$CONVENIO" -F "rubroId=$RUBRO_MAT" -F "valor=99999999.99" \
  -F "fechaSoporte=$ANIO-11-15" -F "proveedorNombre=Proveedor Demo SAS" \
  -F "proveedorNit=900.123.456-6" | jq -r .id)
curl -s -o /tmp/sobre.json -w '%{http_code}\n' -X POST "$API/gastos/$SOBRE/confirmacion" \
  "${H[@]}" -H 'Content-Type: application/json' -d "{\"rubroId\":\"$RUBRO_MAT\"}"
jq '{status, codigo, detail}' /tmp/sobre.json

post /consultas-normativas '{"pregunta":"¿Dónde deben registrarse las entidades que pretenden ser calificadas en el régimen tributario especial?"}' |
  jq '{estadoRespuesta, mejorPuntaje, citas: [.citas[] | {tituloDocumento, articulo, puntaje}]}'
post /consultas-normativas '{"pregunta":"¿Puedo deducir una multa de tránsito?"}' |
  jq '{estadoRespuesta, mejorPuntaje, citas: (.citas | length)}'

INFORME=$(curl -s -X POST "$API/convenios/$CONVENIO/informes" "${H[@]}" \
  -H "Idempotency-Key: readme-informe-$SUFIJO" -H 'Content-Type: application/json' \
  -d "{\"fechaCorte\":\"$ANIO-12-31\"}")
echo "$INFORME" | jq '{id, total, estado, pdfUrl}'
INFORME_ID=$(echo "$INFORME" | jq -r .id)
curl -s "$API/informes/$INFORME_ID/pdf" "${H[@]}" -o /tmp/informe.pdf
head -c 4 /tmp/informe.pdf; echo

B64=$(base64 -w0 tests/fixtures/soportes/factura-transporte.jpg)
printf '%s' "{\"convenioId\":\"$CONVENIO\",\"rubroId\":\"$RUBRO_TRA\",\"valor\":\"250000.00\",\"fechaSoporte\":\"$ANIO-11-15\",\"proveedor\":{\"nombre\":\"Proveedor MCP\",\"nit\":\"9001234566\"},\"soporte\":{\"nombreArchivo\":\"factura-mcp.jpg\",\"contentType\":\"image/jpeg\",\"contenidoBase64\":\"$B64\"},\"confirmar\":false,\"idempotencyKey\":\"readme-mcp-$SUFIJO\"}" |
  docker compose exec -T mcp sh -c 'cat > /tmp/mcp-args.json'
MCP=$(docker compose exec -T mcp sh -c 'python -m financia_mcp.cli --token "$FINANCIA_SERVICE_TOKEN" --org 11111111-1111-1111-1111-111111111111 --user 22222222-2222-2222-2222-222222222222 call registrar_gasto --args-file /tmp/mcp-args.json')
echo "$MCP" | jq '.structuredContent | {gastoId, estado, aviso}'
GASTO_MCP=$(echo "$MCP" | jq -r .structuredContent.gastoId)

curl -s "$API/auditoria?entidad=Gasto&entidadId=$GASTO" "${H[@]}" |
  jq '[.items[] | {accion, actorTipo}]'
curl -s "$API/auditoria?entidad=Gasto&entidadId=$GASTO_MCP" "${H[@]}" |
  jq '[.items[] | {accion, actorTipo}]'
curl -s "$API/auditoria?entidad=PropuestaExtraccion&pageSize=20" "${H[@]}" |
  jq --arg g "$GASTO_MCP" '[.items[] | select(.cambios.gastoId==$g) | {accion, actorTipo}]'
```

> En macOS, `base64 -w0` no existe. Usa `base64 < archivo | tr -d '\n'`.

---

## 6. Cómo probar

Todos los comandos se ejecutan desde la raíz. Para `pytest` y las Skills se
necesita el `.venv` y el `db` publicado en `localhost:5432`; el stack de Docker
ya lo deja así.

Preparación única del entorno de pruebas en el host:

```powershell
uv venv
uv pip install -r requirements-dev.txt
$env:PYTHONPATH = "src"
```

```bash
uv venv
uv pip install -r requirements-dev.txt
export PYTHONPATH=src
```

### 6.1 Suite completa (`pytest`)

```powershell
.venv\Scripts\python.exe -m pytest -q
```

**Esperado:** `116 passed, 1 skipped` (la prueba real de Gemini se omite sin
`RUN_LLM_TESTS=1`). Tarda unos **30 segundos**. Requiere `.env` y PostgreSQL.

### 6.2 Prueba real de Gemini (consume cuota)

```powershell
$env:RUN_LLM_TESTS = "1"
.venv\Scripts\python.exe -m pytest tests/integration/test_c6_llm_real.py -q
```

**Esperado:** `1 passed` en **5–15 segundos**. Necesita `GEMINI_API_KEY` con
cuota; sin clave se omite. Consume una llamada real al modelo.

### 6.3 Frontend (`npm test`)

```powershell
cd web
npm ci
npm test
```

**Esperado:** `Test Files 1 passed`, `Tests 3 passed` en **~45 segundos** la
primera vez (incluye `npm ci`); las siguientes corridas tardan menos. Requiere
Node 20. Si no tienes Node, puedes usar la imagen del build:

```powershell
docker run --rm -v "${PWD}:/app" -w /app node:20-alpine sh -c "npm ci --no-audit --no-fund && npm test"
```

### 6.4 Skill `arch-guard` (fronteras DDD y MCP)

```powershell
.venv\Scripts\python.exe skills\arch-guard\scripts\arch_guard.py
```

**Esperado:** las seis reglas B1–B6 con `Violaciones: 0` y
`OK: 0 violaciones de arquitectura.` Tarda **~1 segundo**. Sale con código `1`
si una frontera se rompe.

### 6.5 Skill `bdd-pytest-sync --strict` (cobertura Must)

```powershell
.venv\Scripts\python.exe skills\bdd-pytest-sync\scripts\bdd_pytest_sync.py --strict
```

**Esperado:** `Cobertura Must: 24/24 (100%)` y
`OK: todos los escenarios Must tienen prueba directa.` Tarda **<1 segundo** y
sale con `0`. Si un escenario Must queda sin prueba directa, sale con `1`.

### 6.6 Script de carga (NFR-01 / NFR-04)

Primero siembra el conjunto de carga (50 ESAL, 100 Convenios, 500 Gastos):

```powershell
.venv\Scripts\python.exe scripts\seed_carga.py --reset
```

**Esperado:** `esal: 50`, `convenios: 100`, `gastos: 500` en **~5 segundos**.

Carga de humo de 60 segundos a 20 RPS:

```powershell
.venv\Scripts\python.exe scripts\load_test.py --rps 20 --duration 60
```

**Esperado:** un JSON con `rpsAlcanzado` cercano a `20`, percentiles P50/P95/P99,
`tasa5xx` y `objetivoSostenido`. Tarda **~60 segundos** y escribe
`evidence/e2/load-nfr01.json` y `.md`. La ventana oficial de NFR-01 es de
10 minutos:

```powershell
.venv\Scripts\python.exe scripts\load_test.py --rps 20 --duration 600 --confirm-ratio 0.01
```

**Esperado:** 12.000 peticiones, P95 ≤ 300 ms, P99 ≤ 800 ms y 0 % de 5xx.
Tarda **~10 minutos**.

### 6.7 Gobierno de especificación (`rtm-audit`)

Antes de cualquier commit:

```powershell
.venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py
```

**Esperado:** `Errores: 0`, 15 RF + 11 NFR, 42 escenarios y 42 filas RTM.
Tarda **<1 segundo**. No modifica los YAML ni los `.feature`.

---

## 7. Ejecutar sin Docker

Se necesita un PostgreSQL 16 con la extensión `pgvector`. Puede ser un
PostgreSQL nativo o solo el contenedor de base de datos:

```powershell
docker compose up -d db
```

1. Crea el entorno y activa las dependencias:

   ```powershell
   uv venv
   uv pip install -r requirements-dev.txt
   .venv\Scripts\Activate.ps1
   $env:PYTHONPATH = "src"
   ```

2. Edita `.env` para que el host sea `localhost` (el contenedor `db` no existe
   desde el proceso local):

   ```dotenv
   DATABASE_URL=postgresql+asyncpg://financia:change-me-local@localhost:5432/financia
   API_BASE_URL=http://127.0.0.1:8000
   ```

3. Espera la base, crea el esquema, siembra y carga el corpus:

   ```powershell
   python scripts/wait_for_db.py --timeout 60
   python scripts/seed.py
   python scripts/ingest_corpus.py
   ```

   No hay Alembic en este prototipo: `scripts/seed.py` llama a
   `crear_esquema()`, que crea los siete esquemas y las tablas con
   `Base.metadata.create_all`. La ingesta es idempotente y versiona el corpus.

4. Arranca la API:

   ```powershell
   python -m uvicorn financia.main:app --reload --port 8000
   ```

5. En otra terminal, arranca MCP y la SPA:

   ```powershell
   $env:PYTHONPATH = "src"
   $env:API_BASE_URL = "http://127.0.0.1:8000"
   python -m financia_mcp.server --transport streamable-http
   ```

   ```powershell
   cd web
   npm ci
   npm run dev
   ```

   La SPA queda en **http://localhost:5173** y Vite proxya `/api` a
   `http://localhost:8000`.

En bash, los equivalentes son `uv venv`, `source .venv/bin/activate`,
`export PYTHONPATH=src`, y los mismos comandos de Python.

---

## 8. Herramientas MCP

El servidor expone **exactamente cinco** herramientas:

| Herramienta | Permiso | Efecto |
| :--- | :--- | :--- |
| `registrar_gasto` | `gastos:propose` (agente) | Crea un Gasto Propuesto y su Propuesta; con `confirmar=true` exige humano + `gastos:write`. |
| `consultar_saldo_rubro` | `fondos:read` | Devuelve Tope, ejecutado, Saldo disponible y límite administrativo. |
| `listar_gastos` | `gastos:read` | Lista con filtros y paginación. |
| `generar_informe` | `informes:generate` | Genera el Informe y devuelve el PDF en base64. |
| `buscar_normativa` | `normativa:read` | RAG con Citas o `SinFundamento`. |

No existe una sexta herramienta de confirmación. El agente no abre conexiones a
PostgreSQL: todo viaja por HTTP a la API.

### 8.1 Inspector MCP

Con Node 20 instalado:

```powershell
npx @modelcontextprotocol/inspector
```

Abre la URL que imprime el inspector (por defecto `http://localhost:6274`),
elige transporte **Streamable HTTP** y usa:

- **URL:** `http://localhost:8001/mcp`
- **Header `Authorization`:** `Bearer <FINANCIA_SERVICE_TOKEN>`
- **Header `X-Organizacion-Id`:** `11111111-1111-1111-1111-111111111111`
- **Header `X-User-Id`:** `22222222-2222-2222-2222-222222222222`

El token se lee del `.env`; no lo publiques. Si el inspector no está instalado,
la CLI versionada hace las mismas llamadas:

```powershell
docker compose exec -T mcp sh -c `
  'python -m financia_mcp.cli --token "$FINANCIA_SERVICE_TOKEN" --org 11111111-1111-1111-1111-111111111111 --user 22222222-2222-2222-2222-222222222222 list-tools'
```

### 8.2 Ejemplo `consultar_saldo_rubro`

```powershell
$args = @{
  convenioId = "55555555-5555-5555-5555-555555555555"
  rubroId = "77777777-7777-7777-7777-777777777777"
} | ConvertTo-Json -Compress
$args | docker compose exec -T mcp sh -c "cat > /tmp/mcp-args.json"
docker compose exec -T mcp sh -c `
  'python -m financia_mcp.cli --token "$FINANCIA_SERVICE_TOKEN" --org 11111111-1111-1111-1111-111111111111 --user 22222222-2222-2222-2222-222222222222 call consultar_saldo_rubro --args-file /tmp/mcp-args.json'
```

**Esperado:** `structuredContent.convenioId`, `rubroId`, `tope`,
`saldoDisponible` y `limiteAdministrativo`. Si el Saldo del seed ya cambió por
la demo, el valor será el actual, no el inicial.

### 8.3 Ejemplo `registrar_gasto`

El paso 9 de la demostración ya lo ejecuta con el PDF de transporte. La forma
mínima, sin `base64` manual, es el script versionado:

```powershell
$env:FINANCIA_SERVICE_TOKEN = (Get-Content .env |
  Where-Object { $_ -match '^FINANCIA_SERVICE_TOKEN=' }) -replace '^FINANCIA_SERVICE_TOKEN=',''
$env:MCP_URL = "http://127.0.0.1:8001/mcp"
$env:ORGANIZACION_ID = "11111111-1111-1111-1111-111111111111"
$env:USUARIO_ID = "22222222-2222-2222-2222-222222222222"
$env:CONVENIO_ID = "55555555-5555-5555-5555-555555555555"
$env:RUBRO_ID = "77777777-7777-7777-7777-777777777777"
.venv\Scripts\python.exe scripts\mcp\demo_herramientas.py
```

**Esperado:** lista las cinco herramientas y llama a `consultar_saldo_rubro`,
`listar_gastos`, `registrar_gasto` (`confirmar=false`), `generar_informe` y
`buscar_normativa`. El Gasto queda `Propuesto`; el agente no confirma.

---

## 9. Solución de problemas

| Síntoma | Causa probable | Acción |
| :--- | :--- | :--- |
| `Bind for 0.0.0.0:8000 failed: port is already allocated` | Otro proceso usa 8000, 8001 o 5432. En Windows suele ser un PostgreSQL local o un contenedor viejo. | `netstat -ano | Select-String ":8000"`, identifica el PID con `Get-Process -Id <PID>` y ciérralo; o `docker compose down` si es un stack anterior. Para 5432, detén el servicio local de PostgreSQL (`Get-Service *postgres*`). Solo `WEB_PORT` es configurable. |
| `init` termina con error o la API no arranca | PostgreSQL aún no está listo, o el seed/ingesta falló. | `docker compose logs init --tail 50`; `docker compose logs db --tail 50`. El `init` espera hasta 60 s y el healthcheck de `db` reintenta 20 veces cada 5 s. Cuando `db` esté `healthy`, vuelve a ejecutar `docker compose up -d init`. |
| `init` se queda esperando y `db` no pasa a `healthy` | Primer arranque lento, volumen corrupto o poca memoria. | Espera 1–2 minutos; `docker compose ps` debe mostrar `db (healthy)`. Si no, `docker compose logs db`; como último recurso `docker compose down -v` (borra la base local y vuelve a sembrar). |
| `init` espera 60 s y falla con `Tiempo de espera agotado` después de cambiar `POSTGRES_PASSWORD` o `DATABASE_URL` | El volumen existente conserva la contraseña con la que se inicializó; PostgreSQL ignora `POSTGRES_PASSWORD` en un volumen ya creado. | Usa las mismas credenciales del volumen o `docker compose down -v` y vuelve a levantar (borra los datos locales). |
| `/ready` responde 500 con `pgvector no está instalada` | El volumen se creó con una imagen PostgreSQL sin pgvector o no se ejecutó `infra/postgres/init.sql`. | `docker compose exec db psql -U financia -d financia -c "CREATE EXTENSION IF NOT EXISTS vector;"` y `docker compose restart api`. Verifica con `SELECT extversion FROM pg_extension WHERE extname = 'vector';`. |
| `429` o `quota exceeded` de Gemini | Se agotó la cuota gratuita o se superó el límite por minuto. | Pasa a simulado: en `.env` pon `LLM_MODE=simulated` y `EMBEDDING_MODE=simulated`, luego `docker compose up -d --build`. Sin clave también arranca simulado. La demo sigue completa; no se inventan datos reales. |
| La SPA no ve la API (errores de red o 404) | Se abrió `index.html` como archivo, la API no está healthy o el proxy no está en el puerto correcto. | Abre **http://localhost:5173**, no `file://`. Comprueba `http://localhost:8000/health` y `docker compose ps`. En desarrollo Vite proxya `/api` a `localhost:8000`; en Docker nginx proxya `/api` a `api:8000`. Revisa `docker compose logs web api`. |
| `401 NO_AUTENTICADO` en todas las llamadas | Faltan `X-Organizacion-Id` o `X-User-Id`, o el token de servicio no coincide. | Usa los UUID del seed y el `FINANCIA_SERVICE_TOKEN` del `.env`. En MCP, el token va en `Authorization: Bearer ...` y la identidad en las cabeceras. |
| `409 CONFLICTO_CONCURRENCIA` al confirmar | Dos confirmaciones compiten por el mismo Convenio. | Reintenta; el bloqueo optimista y el `CHECK ejecutado <= tope` impiden el saldo negativo. Es el comportamiento esperado de `NFR-11`. |

---

## 10. Estructura del repositorio

```text
Financ-IA/
├── src/financia/
│   ├── api/                 # Routers, schemas, Problem Details, composición
│   ├── contexts/            # 6 bounded contexts (domain/application/infrastructure)
│   └── shared/              # Config, DB, outbox, idempotencia, logging
├── src/financia_mcp/        # Servidor MCP y las 5 herramientas
│   └── tools/               # registrar_gasto, consultar_saldo_rubro, ...
├── web/                     # React 18 + Vite + Vitest
│   ├── src/api/             # Cliente HTTP, identidad y formato
│   ├── src/features/        # Convenios, gastos, normativa
│   └── src/tests/           # Pruebas Vitest
├── tests/                   # unit, integration, contract, concurrency, resilience
├── scripts/                 # seed, ingesta, carga, concurrencia, MCP
├── infra/postgres/          # init.sql (CREATE EXTENSION vector)
├── specs/007-prototipo-financia/
│   ├── plan.md              # Plan y trazabilidad RF/NFR
│   ├── data-model.md        # Modelo físico y restricciones
│   ├── contracts/           # OpenAPI, herramientas MCP y eventos
│   └── quickstart.md        # Recorrido de referencia
├── docs/
│   ├── specs/               # SDD YAML, features Gherkin, prompt-logbook-2
│   └── e2/                  # Informe, DECISIONES, limitaciones y figuras
├── skills/                  # arch-guard y bdd-pytest-sync
├── evidence/e2/             # Salidas reales: NFR, cobertura, PDFs, cargas
├── corpus/                  # 3 documentos normativos versionados
├── prompts/                 # Prompts de extracción y normativa versionados
├── docker-compose.yml       # db, init, api, mcp, web
├── Dockerfile.api           # Python 3.12 + FastAPI
├── Dockerfile.mcp           # Python 3.12 + servidor MCP
├── Dockerfile.web           # Node 20 build + nginx
└── .env.example             # Variables de entorno sin secretos
```

Las Skills de gobernanza (`ddd-bdd-impact`, `rtm-audit`) viven en
`.claude/skills/`; las Skills del producto (`arch-guard`,
`bdd-pytest-sync`) en `skills/`.

---

## 11. Limitaciones conocidas

Estas cinco limitaciones son las que alimentan la sección 6 del informe
(`docs/e2/06-limitaciones.md`):

- **Autenticación de prototipo, no de producción.** La API confía en
  `X-Organizacion-Id`, `X-User-Id`, `X-Actor-Tipo` y `X-Scopes`; no hay JWT ni
  RLS. Cualquiera con las cabeceras correctas actúa como ese usuario. El
  aislamiento multi-tenant se apoya en filtros de aplicación y pruebas, no en
  políticas de base (`NFR-10`).
- **La extracción es síncrona.** `POST /gastos/{gastoId}/propuesta` ejecuta la
  cadena de reintentos dentro del request; con timeout de 12 s y esperas de
  1/2/4 s el peor caso puede acercarse a 55 s. El aviso de `NFR-06` y la
  extracción asíncrona de `AD-05` no están implementados como se describen.
- **La Confianza no está calibrada.** El modelo devuelve confianzas altas
  (frecuentemente `1.0` en modo real) que no se compararon contra un conjunto
  etiquetado. `NFR-08` (≥ 90 % de campos, ≥ 95 % en NIT y valor) no se midió.
- **El outbox no tiene despachador.** `GastoConfirmado` y `PropuestaEmitida` se
  escriben en `shared.outbox_eventos` dentro de la transacción, pero ningún
  proceso marca `published_at` ni publica a consumidores. La entrega “al menos
  una vez” de `AD-03` no está implementada.
- **Corpus acotado y umbral en degradación.** El corpus tiene 3 documentos y 8
  Fragmentos; una pregunta sobre una norma que no esté allí devuelve
  `SinFundamento` aunque la norma exista. Sin embeddings, la recuperación es
  léxica y el mismo `0.75` no mide relevancia semántica; `NFR-03`, `NFR-09`
  con 30 + 10 preguntas y `NFR-10` con 100 pruebas no están medidos.

---

## 12. Evidencia y verificación

- Evidencia real de NFR, cargas, concurrencia, resiliencia y cobertura:
  [`evidence/e2/`](evidence/e2/).
- Matriz escenario → prueba: [`evidence/e2/cobertura-bdd.md`](evidence/e2/cobertura-bdd.md).
- Decisiones AD-01..AD-07: [`docs/e2/DECISIONES.md`](docs/e2/DECISIONES.md).
- Bitácora de sesiones IA: [`docs/specs/prompt-logbook-2.md`](docs/specs/prompt-logbook-2.md).
- Contratos: [`specs/007-prototipo-financia/contracts/`](specs/007-prototipo-financia/contracts/).

La verificación de cierre de este README se hizo desde un clon limpio del
repositorio, siguiendo esta misma página: `docker compose up --build`, los 10
pasos, `pytest -q`, `arch-guard`, `bdd-pytest-sync --strict` y `npm test`. La
transcripción y los huecos encontrados están en la entrada **PL-14** de la
bitácora.

---

## 13. Entregable 3: pruebas, evals y graders

### 13.0 CI — el grader determinista en cada push (EV-12)

El pipeline de GitHub Actions [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
ejecuta el grader determinista completo en cada push a `entregable-3` y en
cada pull request, contra un PostgreSQL 16 con pgvector fresco:
compilación, `ruff`, `mypy`, `arch-guard`, auditoría de dependencias,
`test-quality-guard`, `seg-code-audit`, suite con cobertura ≥ 80 %,
`bdd-pytest-sync --strict`, trazabilidad `rf()/nfr()/seg()` y el juego de
control del pipeline de evals (todo en modo simulado, sin claves). Es la
implementación de "evaluar los artefactos antes de integrarlos al
repositoritorio" (EV-12): un push rojo no se integra.

Especificación: [`specs/008-pruebas-evals-graders/`](specs/008-pruebas-evals-graders/).
Todo lo siguiente corre sobre el stack de la sección 2 (la base de datos para
las pruebas de integración) y el venv del repositorio
(`requirements.txt` + `requirements-dev.txt`).

### 13.1 Suite de pruebas con cobertura ≥ 80 % (EV-01..EV-04)

```bash
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc
```

**Esperado:** 189 pruebas en verde y cobertura de líneas **≥ 80 %** sobre la
lógica de negocio (capas `domain` + `application` de los seis contexts y
`financia_mcp`); el comando falla si el umbral no se alcanza. Trazabilidad:

```bash
.venv/bin/python scripts/verificar_trazabilidad_pruebas.py   # 0 huérfanas, 24/24 Must
```

### 13.2 Golden Dataset (EV-05, EV-06)

```bash
.venv/bin/python evals/graders/validador_dataset.py
```

**Esperado:** `OK: dataset válido — tareas: 20, categorías: 4/4, controles: 2`.
Las 20 tareas de ingeniería (reglas de negocio, defectos, casos borde,
refactor) viven en [`evals/golden/`](evals/golden/), cada una con criterios de
aceptación verificables automáticamente.

### 13.3 Pipeline de graders (EV-07..EV-12)

Un solo comando, sin claves externas (el juez degrada a modo simulado
determinista):

```bash
.venv/bin/python evals/run_pipeline.py --juego-control   # valida el pipeline (~1 min)
.venv/bin/python evals/run_pipeline.py --dataset        # corrida completa
```

**Esperado en `--juego-control`:** `T-CTRL-01: PASS` en ambos graders,
`T-CTRL-02: FAIL` (detecta la prueba engañosa) y exit 0. El grader
determinista ejecuta compilación, `ruff`, `mypy`, `arch-guard`,
`audit_dependencias`, `pytest` con cobertura, `bdd-pytest-sync --strict` y
validación de contratos; el
LLM-as-a-Judge califica con la rúbrica de
[`evals/graders/rubrica.yaml`](evals/graders/rubrica.yaml) (1 a 5 por
dimensión: calidad, legibilidad, cobertura de casos borde, pruebas engañosas).
Reporte: `evals/reports/corrida-*.md` y `.json`. **Exit 1 bloquea la
integración del artefacto** (EV-12).

### 13.4 Calibración humano vs. juez (EV-09)

```bash
.venv/bin/python evals/calibracion/calibracion_juez.py --modo simulado
```

**Esperado:** acuerdo Pass/Fail ≥ 0,80 sobre la muestra de 10 artefactos
revisados por el equipo ([`evals/calibracion/muestra.csv`](evals/calibracion/muestra.csv));
la matriz queda en [`evals/calibracion/calibracion.md`](evals/calibracion/calibracion.md).

### 13.5 Mediciones NFR del Entregable 3 (EV-04)

```bash
.venv/bin/python scripts/medir_nfr_e3.py --duracion 60 --muestras 10
```

**Esperado:** NFR-01..04, NFR-06 y NFR-11 medidos con evidencia en
[`evidence/e3/`](evidence/e3/) (P95/P99 y tasa 5xx); NFR-05/07/08/09/10 se
declaran "no medidos" con su razón (regla E2-05: sin medición reproducible no
se declara cumplimiento).

### 13.6 Evidencia del Entregable 3

- Cobertura y línea base: [`evidence/e3/cobertura-baseline.md`](evidence/e3/cobertura-baseline.md),
  [`evidence/e3/cobertura-final.md`](evidence/e3/cobertura-final.md).
- Brecha BDD y trazabilidad: [`evidence/e3/brecha-bdd.md`](evidence/e3/brecha-bdd.md),
  [`evidence/e3/bdd-sync-baseline.md`](evidence/e3/bdd-sync-baseline.md).
- Mediciones NFR: [`evidence/e3/nfr-e3-resumen.md`](evidence/e3/nfr-e3-resumen.md).
- Corridas del pipeline: [`evals/reports/`](evals/reports/).
- Calibración: [`evals/calibracion/calibracion.md`](evals/calibracion/calibracion.md).

## 14. Entregable 3: seguridad del código generado por IA

Especificación: [`specs/009-seguridad-codigo-ia/`](specs/009-seguridad-codigo-ia/).
Modelado de amenazas y matriz de exposición por endpoint/contexto:
[`threat-model.md`](specs/009-seguridad-codigo-ia/threat-model.md).

### 14.1 Vectores cubiertos

| Vector | Amenaza (OWASP / STRIDE) | Superficie | Control |
| :--- | :--- | :--- | :--- |
| V1 | Control de acceso roto / escalamiento (A01, Spoofing/Elevation) | `deps.py::obtener_actor`, MCP | membresía + estado + rol contra `identidad.usuarios`; 401 genérico |
| V2 | Inyección SQL, prompt y logs (A03, Tampering) | rutas, filtros, RAG, cabeceras de correlación | ORM parametrizado, generación anclada a Fragmentos, `_id_seguro` |
| V3 | Exposición de secretos y datos (A02/A09, Information Disclosure) | `.env*`, logs, errores, evidencia LLM | `SecretStr`, comparación en tiempo constante, logs solo con metadatos |
| V4 | Dependencias alucinadas/vulnerables (A06, Supply Chain) | requirements | `scripts/auditar_dependencias.py` + snapshot con fecha de corte |

### 14.2 Batería de pruebas negativas (20)

```bash
.venv/bin/python -m pytest tests/security -m seg -q
```

**Esperado:** `20 passed`. Cada prueba declara su vector y su requisito
`SEG-xx` con el marcador `seg(...)`; la trazabilidad la consume
`bdd-pytest-sync --strict` sin marcarlas como huérfanas.

- V1: 9 pruebas (`test_seg_v1_control_acceso.py`), incluida la mutación de
  regresión que retira el control de membresía y demuestra que la prueba
  cross-tenant fallaría.
- V2: 4 pruebas de inyección (`test_seg_v2_inyeccion.py`) + 2 de parámetros
  (`test_seg_v5_parametros.py`), con dobles de «control relajado» declarados
  en el docstring.
- V3: 3 pruebas (`test_seg_v3_secretos.py`).
- V4: 2 pruebas (`test_seg_v4_dependencias.py`).

### 14.3 Auditoría de dependencias

```bash
.venv/bin/python scripts/auditar_dependencias.py            # pip-audit si hay red
.venv/bin/python scripts/auditar_dependencias.py --offline  # snapshot versionado
```

**Esperado:** exit 0, 26 requirements resueltos y 0 CVEs. Si no hay red ni
snapshot, el script declara `no_medido: true` con su motivo y sale 1 (nunca
Pass por omisión). Un hallazgo bloquea el repo en el grader determinista
(verificación `audit_dependencias`).

### 14.4 Antes y después

- Antes: [`evidence/e3/seguridad-antes.md`](evidence/e3/seguridad-antes.md) —
  contra `deps.py` sin membresía/rol, 6 ataques V1 triunfan (lectura y
  confirmación cross-tenant, rol por cabecera, usuario fantasma).
- Después: [`evidence/e3/seguridad-despues.md`](evidence/e3/seguridad-despues.md)
  — 20/20 en verde contra el código endurecido.
- Dependencias: [`evidence/e3/dependencias-audit.md`](evidence/e3/dependencias-audit.md)
  — CVE de pytest 8.4.2 corregido y corrida oficial sin hallazgos.

**Límite declarado:** la inyección de prompt se mide con el adaptador
simulado determinista y con un doble que obedece la instrucción; el modelo
Gemini real no se invoca sin `GEMINI_API_KEY` y se declara «no medido» en la
evidencia.

### 14.5 Gates de commit

```bash
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc
ruff check src tests
.venv/bin/python -m mypy --no-incremental
.venv/bin/python skills/arch-guard/scripts/arch_guard.py
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write
.venv/bin/python evals/graders/grader_determinista.py --repo
```

**Esperado:** suite en verde con cobertura ≥ 80 %, `ruff` limpio, 0 errores de
`mypy` en 159 archivos, 0 violaciones de `arch-guard`, 24/24 Must y 0
huérfanas, `rtm-audit` con 0 errores y `REPO: PASS` en el grader.

## 15. Entregable 3: Skills de control sobre la IA y revisión humana

Especificación: [`specs/010-skills-revision-humana/`](specs/010-skills-revision-humana/).
Dos Skills nuevas (distintas a las de E1/E2) que reutilizan la infraestructura
de los specs 008/009 y se integran al grader determinista como verificaciones
del repo (SK-11).

### 15.1 Skill `test-quality-guard` — calidad de pruebas IA con rúbrica

```bash
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py
```

**Esperado:** tres dimensiones en `PASS` sobre `tests/` —
`pruebas_enganosas` (reutiliza el detector
[`evals/graders/heuristica_pruebas.py`](evals/graders/heuristica_pruebas.py),
calificación 4/5), `trazabilidad_requisitos` (0 huérfanas, política E2-04) y
`casos_borde` (≥ 10 % de pruebas con camino negativo; el árbol real tiene
36,4 %, calificación 5/5). Exit 0, < 10 s. Contra el artefacto engañoso
del Golden Dataset:

```bash
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py \
  evals/golden/defectos/artefactos/T-CTRL-02/test_control_enganoso.py
```

**Esperado:** `pruebas_enganosas: FAIL` (los cuatro engaños detectados) y
exit 1. Las dimensiones `calidad_codigo` y `legibilidad` de la rúbrica siguen
siendo del LLM-as-a-Judge (EV-08).

### 15.2 Skill `seg-code-audit` — auditoría de seguridad del código IA

```bash
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py
```

**Esperado:** `bateria_seguridad: PASS` (20 pruebas negativas, requiere el
stack de la sección 2), `dependencias: PASS` (modo `snapshot`, offline,
determinista) y `secretos: PASS` (0 credenciales con formato real en los
archivos versionados). Exit 0, ~1 min. Con `--online` usa pip-audit para CVEs.

### 15.3 Informe de revisión humana

[`docs/e3/informe-revision-humana.md`](docs/e3/informe-revision-humana.md) —
tabla defecto → dónde se detectó → quién/cómo se corrigió → evidencia, con
los casos reales del Entregable 3: los 19→45 errores ocultos de `mypy`, los
falsos positivos del detector y del juez (calibración 0,80 → 1,00), el
`-k diez_mb` sin matches, la evidencia E2 sobrescrita y restaurada, el
shellHook que depuraba el venv, y las brechas H-1/H-2 + CVE de pytest de
PL-16. Es el insumo de la sección 5 del informe final del curso.

### 15.4 Informe técnico consolidado (punto 5)

[`docs/e3/grupo-3-e3.md`](docs/e3/grupo-3-e3.md) — borrador con las 6
secciones exactas del punto 5.1 del curso (equipo y roles; resumen de
evolución y estado final; estrategia de pruebas y pipeline de evals;
modelado de amenazas y seguridad; construcción asistida por IA y revisión
humana; balance final, limitaciones y lecciones). Los datos del equipo
quedan como `[PENDIENTE]`. Verificación y Word:

```bash
.venv/bin/python scripts/build_reporte_e3.py --verificar   # títulos, palabras, páginas
.venv/bin/python scripts/build_reporte_e3.py               # genera grupo-3-e3.docx
```

El PDF lo exporta el equipo (límite del curso: 25 páginas; el borrador
estima ~9). El `.docx` generado no se versiona (`.gitignore`).

### 15.5 Gates de commit (actualizados)

```bash
.venv/bin/python -m pytest -q --cov --cov-config=tests/coverage/.coveragerc
ruff check src tests
.venv/bin/python -m mypy --no-incremental
.venv/bin/python skills/arch-guard/scripts/arch_guard.py
.venv/bin/python skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py --strict
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write
.venv/bin/python evals/graders/grader_determinista.py --repo
```

**Esperado:** además de los gates de §14.5, el grader incluye
`calidad_pruebas_test_quality_guard [pass]` y
`auditoria_seguridad_seg_code_audit [pass]` (10 verificaciones en total).

