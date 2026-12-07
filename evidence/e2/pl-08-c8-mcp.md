# PL-08 — C8: frontera MCP y agente que solo propone

**Fecha**: 2026-12-07
**Modelo**: DeepSeek V4.1 Flash 1017
**Rama**: `entregable-2`
**Fuente de verdad**: constitución v1.1.0, `docs/specs/sdd/*.yaml`,
`specs/007-prototipo-financia/{plan.md,data-model.md,contracts/}` y
`docs/e2/DECISIONES.md` (AD-01..AD-07).

## 1. Verificación determinista

### 1.1 Suite completa

```text
> .venv\Scripts\python.exe -m pytest -q
..............................s......................................... [ 64%]
.......................................                                  [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  ... StarletteDeprecationWarning ...
=========================== short test summary info ============================
SKIPPED [1] tests\integration\test_c6_llm_real.py:48: Prueba real desactivada...
110 passed, 1 skipped, 1 warning in 23.56s
```

### 1.2 Ruff

```text
> .venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!
```

### 1.3 RTM

```text
> .venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py --write
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
RTM regenerada: docs/specs/rtm.csv y docs/specs/rtm.md
```

## 2. Servidor real

```text
> docker ps --filter "name=financia" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
financia-mcp-1   Up 12 seconds (healthy)   0.0.0.0:8001->8001/tcp, [::]:8001->8001/tcp
financia-api-1   Up 18 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
financia-db-1    Up 5 hours (healthy)      0.0.0.0:5432->5432/tcp, [::]:5432->5432/tcp
```

El servidor MCP arranca en `streamable-http` en el puerto 8001. `tools/list`
devuelve exactamente las cinco herramientas del contrato:

```json
{"herramientas": ["registrar_gasto", "consultar_saldo_rubro", "listar_gastos", "generar_informe", "buscar_normativa"]}
```

## 3. Llamada real a cada herramienta (streamable-http)

Comando:

```powershell
$env:FINANCIA_SERVICE_TOKEN="dev-service-token-local"
$env:PYTHONPATH="src"
.venv\Scripts\python.exe scripts\mcp\demo_herramientas.py
```

Salida real (resumida a los campos de contrato):

```json
{"herramienta":"consultar_saldo_rubro","isError":false,"resultado":{"convenioId":"55555555-5555-5555-5555-555555555555","rubroId":"77777777-7777-7777-7777-777777777777","codigo":"MAT","nombre":"Materiales","tope":"60000000.00","ejecutado":"1500000.00","saldoDisponible":"58500000.00","ejecutadoAdministrativo":"0.00","limiteAdministrativo":"10000000.00","vigenciaInicio":"2026-01-01","vigenciaFin":"2026-12-31","version":1}}
```

```json
{"herramienta":"listar_gastos","isError":false,"resultado":{"items":[{"id":"bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb","estado":"Confirmado","valor":"1500000.00"}],"page":1,"pageSize":5,"total":1}}
```

```json
{"herramienta":"registrar_gasto","isError":false,"resultado":{"gastoId":"d8e4b800-8d05-4c9e-bf6d-06fbf0c32b0e","estado":"Propuesto","valor":"500000.00","fechaSoporte":"2026-06-15","propuesta":{"id":"076969e5-9ecb-4384-8599-000c184cf20a","modelo":"gemini-3.5-flash-lite","versionPrompt":"extraccion@1.0.0","convenioPropuestoId":"55555555-5555-5555-5555-555555555555","rubroPropuestoId":"77777777-7777-7777-7777-777777777777","saldoResultante":"58000000.00"},"saldoRubro":null,"registroAuditoriaId":"ce425649-49b6-46f5-9a78-e76076d9e29d","aviso":null}}
```

```json
{"herramienta":"generar_informe","isError":false,"resultado":{"informeId":"724e5001-0745-485d-9fcb-b7534a9695ef","convenioId":"55555555-5555-5555-5555-555555555555","fechaCorte":"2026-12-07","total":"1500000.00","lineas":1,"saldos":2,"hashPdf":"16a2f50b34fb41bcd392a26e541e88b366cec727cebbd4f8627fb3c7e732491d","pdfBase64Len":3908,"pdfMagic":"%PDF","registroAuditoriaId":"e66de17c-904a-4b7c-97ba-7a282c3b22eb"}}
```

```json
{"herramienta":"buscar_normativa","isError":false,"resultado":{"consultaId":"d8d5c0f2-b4cc-4ab0-985a-1a6bdc4e9756","estadoRespuesta":"SinFundamento","respuesta":"Sin fundamento en el corpus normativo disponible.","umbralRelevancia":0.75,"mejorPuntaje":0.6,"citas":[],"modelo":"gemini-3.5-flash-lite","registroAuditoriaId":"702373c2-f64b-4c3e-8713-9c5a867df185"}}
```

## 4. `SOBRE_EJECUCION` heredado de la API por MCP

El cliente se presenta como humano (`X-Actor-Tipo: Humano`, `gastos:write`);
el MCP reenvía la identidad y el API aplica INV-CON-02. El error es el mismo
Problem Details, sin reformular, y el saldo no cambia.

```json
{
  "herramienta": "registrar_gasto",
  "confirmar": true,
  "isError": true,
  "problema": {
    "type": "https://financia.example/problems/sobre-ejecucion",
    "title": "Sobre-ejecución",
    "status": 409,
    "detail": "El Rubro MAT solo tiene 58500000.00 disponible; se intentó ejecutar 99999999.99",
    "instance": "/api/v1/gastos/652871af-29ff-48db-85f4-4aab0e2deabf/confirmacion",
    "codigo": "SOBRE_EJECUCION",
    "request_id": "75a243fcf0bb44a6bb4cf0b1a5038633",
    "trace_id": "6770f29e059b40fe8999dc773dce5d4f"
  }
}
{"herramienta": "consultar_saldo_rubro", "saldoDisponible": "58500000.00"}
```

El agente (`X-Actor-Tipo: Agente`, sin `gastos:write`) recibe
`403 SIN_PERMISO` y no llama al API; está cubierto por
`tests/contract/test_c8_mcp_tools.py::test_rf12_agente_no_puede_confirmar_y_no_llama_al_api`.

## 5. Transporte stdio

```text
> .venv\Scripts\python.exe scripts\mcp\verificar_stdio.py
{"transporte": "stdio", "herramientas": ["registrar_gasto", "consultar_saldo_rubro", "listar_gastos", "generar_informe", "buscar_normativa"]}
{"convenioId": "55555555-5555-5555-5555-555555555555", ... "saldoDisponible": "58500000.00", ...}
```

Los logs del servidor stdio se envían a stderr; stdout queda reservado al
canal JSON-RPC.

## 6. Flujo del agente (`POST /api/v1/asistente/flujo`)

Llamada real con el Gasto Propuesto creado por `registrar_gasto`:

```json
{
  "flujoId": "72ca9d85-00cd-443b-a5cc-d63916d75c09",
  "gastoId": "5f4c5165-7ae3-416a-a74e-12a318e2e8cb",
  "estado": "EsperandoConfirmacionHumana",
  "pasos": [
    {"paso": "leer_soporte", "estado": "Completado"},
    {"paso": "extraer", "estado": "Completado"},
    {"paso": "proponer_imputacion", "estado": "Completado"},
    {"paso": "verificar_saldo", "estado": "Completado"},
    {"paso": "pedir_confirmacion_humana", "estado": "Completado"}
  ],
  "propuesta": {"id": "2c97e3df-534d-4cb9-9b96-4d4aef395cf7", "rubroCodigo": "MAT", "saldoResultante": "58000000.00"},
  "saldoRubro": {"saldoDisponible": "58500000.00"},
  "requiereConfirmacionHumana": true,
  "codigo": null
}
```

El Gasto consultado sigue en `Propuesto`; no hay Confirmación ni cambio de
`rubros.ejecutado`. La prueba de integración cubre además el bloqueo por
`SOBRE_EJECUCION` y el rechazo de un Gasto ya Confirmado.

## 7. Contratos y fronteras

- `tests/contract/test_c8_mcp_tools.py` verifica 5 herramientas, esquemas de
  entrada, ausencia de `organizacionId`/`estado` en la entrada y los códigos
  401/403/409 sin reformular.
- `tests/contract/test_c8_mcp_tools.py::test_nfr10_mcp_no_importa_orm_ni_contextos_de_negocio`
  inspecciona AST de todo `src/financia_mcp` y prohíbe `sqlalchemy`, `asyncpg`,
  `psycopg`, `financia.api` y cualquier `financia.contexts.*`.
- `tests/unit/test_c8_flujo.py` prueba la máquina de estados sin LLM.
- `tests/integration/test_c8_flujo.py` prueba el endpoint y la no confirmación.
- `tests/integration/test_c8_informes.py` prueba RF-11, total = suma de líneas,
  PDF inmutable e idempotencia del Informe.

## 8. Riesgos abiertos

- La autenticación del prototipo es por cabeceras, no JWT. Un cliente humano
  declara `X-Actor-Tipo: Humano` y `gastos:write`; en producción se sustituirá
  por JWT y scopes firmados. El agente no envía esas cabeceras y recibe 403.
- `POST /asistente/flujo` se añadió primero al OpenAPI porque la misión lo
  exige y el contrato no lo tenía; el contrato es la referencia para la
  implementación.
- El flujo es finito; si crece a ramas paralelas o reanudación, se evaluará un
  motor de workflow (AD-07).
