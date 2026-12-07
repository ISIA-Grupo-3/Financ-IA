# PL-14 — Evidencia de reproducibilidad desde clon limpio (C14)

**Fecha:** 2026-12-07
**Rama:** `entregable-2`
**Commit probado:** `1cd5634 docs(readme): instrucciones verificadas desde clon limpio`
**Clon:** `%TEMP%\financia-verificacion` (`git clone ... -b entregable-2`)
**Entorno:** Windows 11, PowerShell 5.1, Docker 29.10.1, Compose v5.8.1.
**Sin** `GEMINI_API_KEY` en el `.env` del clon: el sistema arrancó en
`LLM_MODE=simulated` y `EMBEDDING_MODE=simulated`.

## 1. Clon y arranque

```powershell
git clone "C:\Users\laura\OneDrive\Datos adjuntos\Documentos\Diego\Financ-IA" `
  "$env:TEMP\financia-verificacion" -b entregable-2
cd "$env:TEMP\financia-verificacion"
Copy-Item .env.example .env
docker compose up -d --build
```

Resultado real:

```text
Container financia-db-1 Healthy
Container financia-init-1 Exited
Container financia-api-1 Healthy
Container financia-mcp-1 Healthy
Container financia-web-1 Healthy
```

```text
NAME             IMAGE                    STATUS                    PORTS
financia-api-1   financia-api             Up (healthy)              0.0.0.0:8000->8000/tcp
financia-db-1    pgvector/pgvector:pg16   Up (healthy)              0.0.0.0:5432->5432/tcp
financia-mcp-1   financia-mcp             Up (healthy)              0.0.0.0:8001->8001/tcp
financia-web-1   financia-web             Up (healthy)              0.0.0.0:5173->80/tcp
```

`docker compose logs init --tail 20`:

```text
PostgreSQL y pgvector disponibles.
Seed C4 aplicado:
  organizacion_id: 11111111-1111-1111-1111-111111111111
  donantes: 2
  convenios: 2
  rubros: 4
  gastos: 1
[warning] ingesta_corpus_degradada ... EMBEDDING_MODE=simulated
[info] ingesta_corpus degradado=True documentos_nuevos=3 documentos_omitidos=0 fragmentos_indexados=8
Ingesta de corpus completada:
  documentos_nuevos: 3
  documentos_omitidos: 0
  fragmentos_indexados: 8
  degradado: True
```

```text
GET /health -> {"estado":"ok"}
GET /ready  -> {"estado":"listo","baseDatos":"ok","pgvector":"ok"}
GET http://localhost:5173/ -> 200
GET http://localhost:5173/healthz -> ok
```

## 2. Recorrido de 10 pasos (modo simulado)

Se ejecutó el bloque PowerShell del README con un Convenio nuevo y el JPG de
transporte versionado.

```text
Paso 1  { id: <uuid>, monto: "100000000.00",
          porcentajeAdministrativo: 0.1,
          limiteAdministrativo: "10000000.00" }
Paso 2  { id: <uuid>, estado: "Propuesto", valor: "500000.00",
          soporte: "application/pdf" }
Paso 3  { modelo: "simulado-determinista", versionPrompt: "extraccion@1.0.0",
          rubroCodigo: "MAT", saldoResultante: "59500000.00" }
        confianzas: 0.96, 0.98, 0.93, 0.99, 0.91
Paso 4  { estado: "Confirmado", valor: "500000.00" }
        { tope: "60000000.00", ejecutado: "500000.00",
          saldoDisponible: "59500000.00" }
Paso 5  { status: 409, codigo: "SOBRE_EJECUCION",
          detail: "El Rubro MAT solo tiene 59500000.00 disponible;
                   se intentó ejecutar 99999999.99" }
        estado del Gasto: "Propuesto"
Paso 6  { estadoRespuesta: "Fundamentada", mejorPuntaje: 1.0,
          umbralRelevancia: 0.75, modelo: "simulado-extractivo" }
        Cita: Estatuto Tributario — Artículos 356-2, 356-3 y 364-5,
        Art. 364-5, versión 1, puntaje 1.0
Paso 7  { estadoRespuesta: "SinFundamento", mejorPuntaje: 0.25 }
        citas: 0
Paso 8  { id: <uuid>, total: "500000.00", estado: "Emitido" }
        primeros bytes del PDF: %PDF
Paso 9  { gastoId: <uuid>, estado: "Propuesto", aviso: null,
          propuestaModelo: "simulado-determinista" }
Paso 10 Auditoría del Gasto humano:
        confirmar_gasto  Humano
        registrar_gasto  Humano
        Auditoría del Gasto MCP:
        registrar_gasto  Agente
        PropuestaExtraccion:
        proponer_imputacion  Agente
```

## 3. Pruebas

```powershell
uv venv
uv pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

```text
SKIPPED [1] tests\integration\test_c6_llm_real.py:48:
  Prueba real desactivada: requiere RUN_LLM_TESTS=1 y GEMINI_API_KEY con cuota.
116 passed, 1 skipped, 1 warning in 48.43s
```

```powershell
.venv\Scripts\python.exe skills\arch-guard\scripts\arch_guard.py
```

```text
[B1] ... Violaciones: 0
[B2] ... Violaciones: 0
[B3] ... Violaciones: 0
[B4] ... Violaciones: 0
[B5] ... Violaciones: 0
[B6] ... Violaciones: 0
OK: 0 violaciones de arquitectura.
```

```powershell
.venv\Scripts\python.exe skills\bdd-pytest-sync\scripts\bdd_pytest_sync.py --strict
```

```text
Escenarios: 42 (Must 24, con prueba directa 24) | Pruebas: 116
Cobertura Must: 24/24 (100%)
OK: todos los escenarios Must tienen prueba directa.
```

```powershell
.venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py
```

```text
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos |
Cobertura: 100% | Filas RTM: 42
Errores: 0
```

```powershell
docker run --rm -v "${PWD}/web:/app" -w /app node:20-alpine `
  sh -c "npm ci --no-audit --no-fund && npm test"
```

```text
✓ src/tests/confirmacion.test.jsx (3 tests) 279ms
Test Files  1 passed (1)
Tests       3 passed (3)
Duration    52.04s
```

```powershell
.venv\Scripts\python.exe scripts\seed_carga.py --reset
.venv\Scripts\python.exe scripts\load_test.py --rps 20 --duration 60
```

```text
Seed de carga C12 aplicado:
{ "esal": 50, "convenios": 100, "gastos": 500,
  "manifest": "evidence\\e2\\carga-seed.json" }

{
  "rpsObjetivo": 20.0,
  "rpsAlcanzado": 20.007,
  "p50Ms": 17.06,
  "p95Ms": 118.14,
  "p99Ms": 614.27,
  "tasa5xx": 0.0,
  "completadas": 1200,
  "objetivoSostenido": true
}
```

## 4. Repo original (no clon)

```text
pytest -q                         -> 116 passed, 1 skipped (25.48 s)
RUN_LLM_TESTS=1 pytest ...        -> 1 passed (6.95 s)
ruff check src tests scripts      -> All checks passed!
arch_guard.py                     -> OK: 0 violaciones
bdd_pytest_sync.py --strict       -> Cobertura Must 24/24, exit 0
rtm_audit.py                      -> Errores: 0, exit 0
```

## 5. Hallazgos de la prueba en limpio

- No faltó ningún archivo versionado: el clon tenía 423 archivos y todos los
  necesarios (`corpus/`, `prompts/`, fixtures, `package-lock.json`,
  `infra/postgres/init.sql`, `scripts/`).
- El quickstart de `specs/007-prototipo-financia/quickstart.md` no es
  ejecutable; el README lo sustituye y la sección 6 debe registrar la deuda.
- Node no está instalado en el equipo; `npm test` se verificó con
  `node:20-alpine`.
- El seed dentro de Docker quedó resuelto con `scripts/_database.py` y el
  servicio `init`; L-05 debe actualizarse.
- Cambiar `POSTGRES_PASSWORD` con un volumen existente no cambia la clave:
  `pg_isready` sigue sano e `init` agota los 60 s. El README documenta usar las
  mismas credenciales o `docker compose down -v`.
- El modelo real sigue siendo `gemini-3.5-flash-lite`; L-01 permanece abierta.
- Siguen abiertos: primer token, despachador del outbox, RLS, NFR-08/09/10 y
  el conjunto etiquetado de 50 soportes.
