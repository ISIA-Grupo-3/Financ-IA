# Quickstart: recorrido de demostración de FinancIA (Entregable 2)

**Feature**: `007-prototipo-financia` | **Date**: 2026-12-06

**Objetivo**: demostrar de extremo a extremo la rebanada vertical de RF-01,
RF-02, RF-03, RF-04, RF-05, RF-06, RF-07, RF-11, RF-12, RF-13, RF-14, RF-15 y
RF-08, RF-09, RF-10, junto con las metas NFR-01, NFR-06 y NFR-11.

**Duración estimada**: 20–30 minutos (sin contar la carga k6 de 10 minutos).

## Prerrequisitos

- Docker Desktop con Docker Compose.
- Python 3.12 y `uv`.
- Node.js 20 y npm.
- `curl` y `jq` (en Windows, `curl.exe` y `jq.exe`).
- Una `GOOGLE_API_KEY` de Google AI Studio para el adaptador real. Para la
  demo sin red, usar `LLM_PROVIDER=simulado`; el adaptador simulado es solo
  para pruebas/demostración y no sustituye datos reales en producción.

## Preparación (una sola vez)

```bash
cp .env.example .env
# Editar .env: DATABASE_URL, JWT_SECRET, GOOGLE_API_KEY y LLM_PROVIDER.
docker compose -f infra/docker-compose.yml up -d postgres
uv sync
uv run alembic upgrade head
uv run python scripts/seed/seed_demo.py
```

El seed crea una organización demo, un usuario tesorero, un usuario director y
un usuario agente, e imprime los JWT de cada uno. Guardar:

```bash
export TOKEN_TESORERO="..."
export TOKEN_DIRECTOR="..."
export TOKEN_AGENTE="..."
export API="http://localhost:8000/api/v1"
```

En PowerShell:

```powershell
$env:TOKEN_TESORERO = "..."
$env:TOKEN_DIRECTOR = "..."
$env:TOKEN_AGENTE = "..."
$env:API = "http://localhost:8000/api/v1"
```

Levantar API, MCP y web en tres terminales:

```bash
uv run uvicorn financia.main:app --reload --port 8000
uv run python -m financia_mcp.server
cd web && npm install && npm run dev
```

**Resultado esperado**: `GET /salud` → 200 `{"estado":"ok"}`;
`GET /listo` → 200 con `baseDatos: ok` y `llm: ok|degradado`; la web abre en
`http://localhost:5173`.

---

## Paso 1. Verificar el stack y las 5 herramientas MCP

```bash
curl -s $API/salud | jq
curl -s $API/listo | jq
uv run python -m financia_mcp.cli list-tools
```

**Resultado esperado**: salud `ok`, listo con base de datos `ok`, y exactamente
cinco herramientas: `registrar_gasto`, `consultar_saldo_rubro`,
`listar_gastos`, `generar_informe`, `buscar_normativa`. No aparece ninguna
herramienta de confirmación directa.

**Cubre**: RF-12, NFR-06 (estado del proveedor), NFR-10 (token por rol).

---

## Paso 2. Registrar el Donante con NIT válido

```bash
curl -s -X POST $API/donantes \
  -H "Authorization: Bearer $TOKEN_TESORERO" \
  -H "Content-Type: application/json" \
  -d '{
    "nit": "900.123.456-6",
    "razonSocial": "Fundación Demo",
    "tipoDonante": "PersonaJuridica"
  }' | jq
```

**Resultado esperado**: 201 con `nit: "9001234566"` (normalizado a 10 dígitos),
`organizacionId` tomado del token. Repetir con el mismo NIT devuelve 409
`RECURSO_DUPLICADO` (INV-DON-01). Un NIT con DV incorrecto devuelve 422.

**Cubre**: RF-01, INV-DON-01, NFR-10.

---

## Paso 3. Registrar el Convenio con Rubros y Topes

Usar el `id` del Donante del paso 2 en `DONANTE_ID`.

```bash
curl -s -X POST $API/convenios \
  -H "Authorization: Bearer $TOKEN_TESORERO" \
  -H "Content-Type: application/json" \
  -d '{
    "donanteId": "DONANTE_ID",
    "nombre": "Convenio Demo 2026",
    "monto": "100000000.00",
    "vigenciaInicio": "2026-01-01",
    "vigenciaFin": "2026-12-31",
    "rubros": [
      {"codigo": "MAT", "nombre": "Materiales", "tope": "60000000.00"},
      {"codigo": "TRA", "nombre": "Transporte", "tope": "40000000.00"}
    ]
  }' | jq
```

**Resultado esperado**: 201 con dos Rubros, `saldoDisponible` igual al Tope de
cada uno (`60000000.00` y `40000000.00`), `porcentajeAdministrativo: 0.1` y
`limiteAdministrativo: 10000000.00`. Si los topes suman COP 100.000.000,01 se
rechaza 422 `SOLICITUD_INVALIDA` (INV-CON-01).

Guardar `CONVENIO_ID`, `RUBRO_MAT_ID` y `RUBRO_TRA_ID`.

**Cubre**: RF-02, RF-15 (límite por defecto), INV-CON-01, INV-CON-04.

---

## Paso 4. Consultar el Saldo disponible inicial del Rubro

```bash
curl -s $API/convenios/$CONVENIO_ID/rubros/$RUBRO_MAT_ID/saldo \
  -H "Authorization: Bearer $TOKEN_DIRECTOR" | jq
```

**Resultado esperado**: `tope: "60000000.00"`, `ejecutado: "0.00"`,
`saldoDisponible: "60000000.00"`, `limiteAdministrativo: "10000000.00"`,
`version: 0`.

**Cubre**: RF-05, RF-12 (misma consulta que la herramienta MCP), NFR-10.

---

## Paso 5. Cargar un Soporte y crear el Gasto Propuesto

Descargar o generar un PDF/JPG/PNG de prueba de 2 MB (`soporte-demo.pdf`).

```bash
curl -s -X POST $API/gastos \
  -H "Authorization: Bearer $TOKEN_TESORERO" \
  -H "Idempotency-Key: demo-gasto-001" \
  -F "soporte=@soporte-demo.pdf;type=application/pdf" \
  -F "convenioId=$CONVENIO_ID" \
  -F "rubroId=$RUBRO_MAT_ID" \
  -F "valor=500000.00" \
  -F "fechaSoporte=2026-11-15" \
  -F "proveedorNombre=Proveedor Demo SAS" \
  -F "proveedorNit=900.123.456-6" \
  -F "esAdministrativo=false" | jq
```

**Resultado esperado**: 201 con `estado: "Propuesto"`, `soporte.contentType:
"application/pdf"`, `soporte.tamanoBytes` ≤ 10.485.760 y `propuesta` aún
`null` o en proceso. El Saldo disponible del Rubro **no** cambia. Un archivo de
10.000.001 bytes o un `.txt` devuelve 422 `SOPORTE_INVALIDO` y no crea Gasto.

Guardar `GASTO_ID`.

**Cubre**: RF-03, INV-GAS-01, NFR-06 (respuesta rápida y extracción
asíncrona).

---

## Paso 6. Obtener la Propuesta de extracción e imputación

```bash
# Si la extracción quedó en proceso, solicitar o reintentar:
curl -s -X POST $API/gastos/$GASTO_ID/extraccion \
  -H "Authorization: Bearer $TOKEN_TESORERO" | jq

# Consultar el Gasto con la propuesta:
curl -s $API/gastos/$GASTO_ID \
  -H "Authorization: Bearer $TOKEN_TESORERO" | jq
```

**Resultado esperado**: `propuesta` con `modelo`, `versionPrompt`, y cinco
campos (`proveedor`, `nit`, `fecha`, `valor`, `items`), cada uno con
`confianza` entre 0 y 1. `convenioPropuestoId` y `rubroPropuestoId` sugeridos;
`saldoResultante` es informativo y el Saldo disponible sigue en
`60000000.00`. La propuesta no se puede modificar (INV-PRO-01).

**Cubre**: RF-04, RF-05, INV-PRO-01, NFR-03, NFR-08.

---

## Paso 7. Corregir el Rubro y confirmar el Gasto (humano)

```bash
curl -s -X POST $API/gastos/$GASTO_ID/confirmacion \
  -H "Authorization: Bearer $TOKEN_TESORERO" \
  -H "Idempotency-Key: demo-confirmacion-001" \
  -H "Content-Type: application/json" \
  -d '{
    "rubroId": "RUBRO_TRA_ID"
  }' | jq
```

**Resultado esperado**: 200 con `estado: "Confirmado"`, `rubroId` corregido a
Transporte, `saldoRubro.saldoDisponible: "39500000.00"` (40.000.000 − 500.000)
y `registroAuditoriaId`. El Saldo del Rubro original (Materiales) permanece en
`60000000.00`. Repetir la misma petición con la misma `Idempotency-Key`
devuelve la misma respuesta sin duplicar el Gasto.

**Cubre**: RF-06, RF-07, NFR-11 (idempotencia), INV-GAS-01, INV-CON-02.

---

## Paso 8. Verificar los rechazos bloqueantes

Ejecutar los cuatro casos y comprobar el `codigo` de Problem Details:

```bash
# 8.1 Sobre-ejecución: intentar confirmar 2.500.000 contra saldo 2.100.000.
#      Resultado: 409 SOBRE_EJECUCION; el Gasto sigue Propuesto y el saldo no cambia.

# 8.2 Fuera de vigencia: fechaSoporte 2025-12-31 (un día antes del inicio).
#      Resultado: 422 FUERA_DE_VIGENCIA; el borde 2026-01-01 y 2026-12-31 se acepta.

# 8.3 Límite administrativo: gasto administrativo de 1.000.000,01 con límite 1.000.000,00.
#      Resultado: 422 LIMITE_ADMINISTRATIVO; 1.000.000,00 exacto se acepta.

# 8.4 Gasto confirmado inmutable: intentar editar valor o imputación de un Confirmado.
#      Resultado: 409 GASTO_CONFIRMADO_INMUTABLE; solo se permite anular con motivo.
```

**Resultado esperado**: los cuatro códigos aparecen exactamente y ningún saldo
queda negativo (INV-CON-02, INV-CON-03, INV-CON-04, INV-GAS-02).

**Cubre**: RF-07, RF-14, RF-15, INV-CON-02/03/04, INV-GAS-02.

---

## Paso 9. Auditar y generar el Informe de ejecución en PDF

```bash
# 9.1 Auditoría: deben aparecer DonanteRegistrado, SoporteCargado,
#     PropuestaEmitida (actor Agente) y GastoConfirmado.
curl -s "$API/auditoria?entidad=Gasto&entidadId=$GASTO_ID" \
  -H "Authorization: Bearer $TOKEN_DIRECTOR" | jq

# 9.2 Informe a la fecha de corte 2026-11-30.
curl -s -X POST $API/informes \
  -H "Authorization: Bearer $TOKEN_DIRECTOR" \
  -H "Idempotency-Key: demo-informe-001" \
  -H "Content-Type: application/json" \
  -d '{"convenioId":"'$CONVENIO_ID'","fechaCorte":"2026-11-30"}' | jq

# 9.3 Descargar el PDF.
curl -s $API/informes/$INFORME_ID/pdf \
  -H "Authorization: Bearer $TOKEN_DIRECTOR" -o informe-demo.pdf
```

**Resultado esperado**: la bitácora muestra las cuatro acciones con
`usuarioId`, `organizacionId`, fecha, acción y cambio, incluida la propuesta
del agente con `actorTipo: "Agente"` (INV-AUD-01). El Informe tiene
`total` exactamente igual a la suma de `lineas`, excluye Gastos Anulados y su
PDF contiene convenio, Fecha de corte, Gastos, Soportes, totales y Saldos.
Intentar `PUT`/`DELETE` sobre `/auditoria/{id}` devuelve 405 y no altera el
registro.

**Cubre**: RF-11, RF-13, INV-INF-01, INV-AUD-01.

---

## Paso 10. Operar por MCP y verificar los límites del agente

```bash
# 10.1 Listar exactamente 5 herramientas.
uv run python -m financia_mcp.cli list-tools

# 10.2 Consultar saldo por MCP.
uv run python -m financia_mcp.cli call consultar_saldo_rubro \
  --token "$TOKEN_AGENTE" \
  --args '{"convenioId":"'$CONVENIO_ID'","rubroId":"'$RUBRO_TRA_ID'"}'

# 10.3 Consulta normativa dentro del corpus: Fundamentada con al menos una Cita.
uv run python -m financia_mcp.cli call buscar_normativa \
  --token "$TOKEN_AGENTE" \
  --args '{"pregunta":"¿Qué gastos admite el régimen tributario especial?"}'

# 10.4 Consulta fuera del corpus: SinFundamento (mejor puntaje ≤ 0,75).
uv run python -m financia_mcp.cli call buscar_normativa \
  --token "$TOKEN_AGENTE" \
  --args '{"pregunta":"¿Puedo deducir una multa de tránsito?"}'

# 10.5 El agente intenta confirmar: debe recibir 403 SIN_PERMISO.
uv run python -m financia_mcp.cli call registrar_gasto \
  --token "$TOKEN_AGENTE" \
  --args '{"convenioId":"'$CONVENIO_ID'","valor":"100000.00","fechaSoporte":"2026-11-15","proveedor":{"nombre":"Proveedor Demo","nit":"900.123.456-6"},"soporte":{"nombreArchivo":"factura.pdf","contentType":"application/pdf","contenidoBase64":"..."},"confirmar":true}'
```

**Resultado esperado**: 5 herramientas; `consultar_saldo_rubro` devuelve el
mismo saldo que la API; la consulta dentro del corpus es `Fundamentada` con
Cita (documento, versión, artículo, fragmento y puntaje > 0,75); la consulta
fuera del corpus es `SinFundamento` sin conclusión normativa; el agente recibe
403 `SIN_PERMISO` al intentar `confirmar=true` y el Gasto sigue Propuesto. Un
humano con `gastos:write` sí puede confirmar, con las mismas invariantes.

**Cubre**: RF-08, RF-09, RF-10, RF-12, INV-NOR-01, INV-DOC-01, NFR-10.

---

## Verificación de NFR (después de los 10 pasos)

```bash
# NFR-01: P95 ≤ 300 ms, P99 ≤ 800 ms, 20 RPS, 10 min.
k6 run scripts/load/nfr01_api.js

# NFR-02: P95 ≤ 6.000 ms, P99 ≤ 10.000 ms, primer token P95 ≤ 2.000 ms, 2 RPS.
k6 run scripts/load/nfr02_asistente.js

# NFR-04: 20 RPS API + 2 RPS asistente, 5xx ≤ 0,5 %.
k6 run scripts/load/nfr04_throughput.js

# NFR-06: proveedor 503, reintentos 1/2/4 s, circuito 5 fallos/60 s abierto 30 s.
uv run pytest tests/resilience/test_nfr06_llm.py -q

# NFR-11: 50 confirmaciones simultáneas, 0 sobre-ejecuciones.
k6 run scripts/concurrency/nfr11_confirmaciones.js

# NFR-08/NFR-09: exactitud y fundamentación sobre conjuntos etiquetados.
uv run python scripts/extraction/nfr08_exactitud.py
uv run python scripts/rag/nfr09_fundamentacion.py
```

Guardar cada salida en `evidence/e2/` con fecha, comando y resultado (E2-05).
Un NFR sin esta evidencia no se declara cumplido.

## Criterios de aceptación del recorrido

- 10/10 pasos completados sin errores no controlados.
- 15/15 RF y 11/11 NFR aparecen en la tabla de trazabilidad de `plan.md`.
- 0 sobre-ejecuciones y 0 saldos negativos en el paso 8 y en NFR-11.
- 100 % de las respuestas `Fundamentada` del paso 10 tienen al menos una Cita.
- El agente no puede confirmar; la confirmación es humana.
- `docs/specs/sdd/*.yaml` y `docs/specs/features/*.feature` no se modifican.

## Solución de problemas

| Síntoma | Causa probable | Acción |
| :--- | :--- | :--- |
| `GET /listo` devuelve `llm: abierto` | Circuit breaker abierto tras fallos | Esperar 30 s o revisar `GOOGLE_API_KEY`; el registro manual sigue disponible. |
| 401 en todas las llamadas | Token vencido o `org` ausente | Volver a ejecutar el seed y exportar los tokens. |
| 422 `SOPORTE_INVALIDO` | Archivo > 10 MB o formato no permitido | Usar PDF/JPG/PNG ≤ 10.485.760 bytes. |
| 409 `CONFLICTO_CONCURRENCIA` | 50 confirmaciones simultáneas sobre el mismo Rubro | Reintentar; el saldo nunca queda negativo. |
| `pgvector` no encontrado | Extensión no creada | `docker compose ...` ejecuta `infra/postgres/init.sql`; verificar `CREATE EXTENSION vector`. |
| PDF sin líneas | No hay Gastos Confirmados con `fecha_soporte <= fechaCorte` | Confirmar un Gasto con fecha de Soporte anterior a la fecha de corte. |
