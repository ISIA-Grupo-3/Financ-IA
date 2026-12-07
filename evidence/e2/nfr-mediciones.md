# Mediciones NFR del Entregable 2 — C12

**Fecha:** 2026-12-07
**Rama:** `entregable-2`
**Modelo de la sesión:** DeepSeek V4.1 Flash 1017
**Fuente de verdad:** `.specify/memory/constitution.md` v1.1.0,
`docs/specs/sdd/requirements.yaml`, `specs/007-prototipo-financia/plan.md`,
`data-model.md`, `contracts/` y `docs/e2/DECISIONES.md` (AD-01..AD-07).

## 1. Entorno real de la medición

| Dato | Valor |
| :--- | :--- |
| Equipo | ASUS Vivobook Pro 15 N6506MJ_Q543MJ |
| CPU | Intel Core Ultra 9 185H, 16 núcleos / 22 hilos |
| RAM | 23,37 GB |
| SO | Windows 10 Home |
| Docker | 29.10.1 |
| Docker Compose | v5.8.1 |
| Contenedores | `financia-api-1`, `financia-db-1`, `financia-mcp-1`, `financia-web-1` |
| API | 1 proceso Uvicorn, puerto 8000 |
| PostgreSQL | 16 + pgvector, puerto 5432 |
| Modelo LLM configurado | `gemini-3.5-flash-lite` (variable `GEMINI_MODEL`) |

Comandos de la sesión, ejecutados sobre el stack Docker del repositorio:

```powershell
.venv\Scripts\python.exe scripts/seed_carga.py --reset
.venv\Scripts\python.exe scripts/load_test.py --rps 20 --duration 60 --confirm-ratio 0.05
.venv\Scripts\python.exe scripts/load_test.py --rps 20 --duration 600 --confirm-ratio 0.01
.venv\Scripts\python.exe scripts/concurrency/nfr11_confirmaciones.py
.venv\Scripts\python.exe scripts/resilience/nfr06_llm.py
.venv\Scripts\python.exe scripts/assistant_latency.py --mode auto --samples 20 --pause 5
.venv\Scripts\python.exe scripts/assistant_latency.py --mode simulado --samples 20 --json-out evidence/e2/nfr02-asistente-simulado.json --md-out evidence/e2/nfr02-asistente-simulado.md
```

## 2. Base sembrada

Salida real del seed:

```text
Seed de carga C12 aplicado:
{
  "esal": 50,
  "convenios": 100,
  "gastos": 500,
  "manifest": "evidence\\e2\\carga-seed.json"
}
```

Verificación directa en PostgreSQL:

```sql
select count(*) from identidad.organizaciones where nombre like 'ESAL Carga %'; -- 50
select count(*) from fondos.convenios c
  join identidad.organizaciones o on o.id=c.organizacion_id
 where o.nombre like 'ESAL Carga %';                                      -- 100
select g.estado, count(*) from ejecucion.gastos g
  join identidad.organizaciones o on o.id=g.organizacion_id
 where o.nombre like 'ESAL Carga %' group by g.estado;
-- Confirmado 300 | Propuesto 200
```

Salida real de `psql`:

```text
 esal
------
   50
(1 row)

 convenios
-----------
       100
(1 row)

   estado   | count
------------+-------
 Confirmado |   300
 Propuesto  |   200
(2 rows)
```

## 3. Tabla por NFR

| NFR | Objetivo | Cómo se midió | Resultado real | Veredicto | Observación |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **NFR-01** | P95 ≤ 300 ms; P99 ≤ 800 ms a 20 RPS durante 10 min | `scripts/load_test.py` con mezcla 99 % lectura / 1 % confirmación, **12.000 peticiones en 600 s** sobre 50 ESAL; corrida inicial de 60 s como precalentamiento | **20,00 RPS**; P95 **32,38 ms**; P99 **79,61 ms**; P50 15,43 ms; máx. 156,42 ms; **0,000 %** 5xx; 12.000/12.000 exitosas | **Cumple** | La ventana de 10 min se sostuvo completa. La corrida de 60 s previa dio P95 65,62 ms / P99 82,12 ms, también dentro de umbral. |
| **NFR-02** | P95 ≤ 6.000 ms; P99 ≤ 10.000 ms; primer token P95 ≤ 2.000 ms | 20 consultas de referencia con Gemini real y pausas de 5 s; corrida simulada adicional para orquestación | Real: P95 **3.510,58 ms**; P99 **6.520,83 ms**; 20/20 completadas, 0 errores LLM. Simulada: P95 **20,27 ms**; P99 **101,08 ms** | **Parcial** | P95/P99 de respuesta completa cumplen. El primer token **no se mide**: el SSE entrega etapas después de generar la respuesta completa. La muestra no se ejecutó a 2 RPS por las pausas de cuota. |
| **NFR-03** | P95 ≤ 12.000 ms; P99 ≤ 20.000 ms en extracción | No se ejecutó en C12 | Sin dato | **No verificado en C12** | La prueba real de extracción de C6 quedó omitida por cuota; no se inventa una medición. |
| **NFR-04** | 20 RPS API + 2 RPS asistente en paralelo, 10 min; 5xx ≤ 0,5 % | API a 20 RPS durante 600 s; asistente medido por separado (20 consultas con pausas) | API: **20,00 RPS durante 600 s**, **0,000 %** 5xx, 12.000/12.000 exitosas. Asistente: 20 consultas secuenciales con pausas | **Parcial** | La parte API de 10 min está medida y cumple; falta la carga combinada con 2 RPS del asistente en paralelo. |
| **NFR-05** | Disponibilidad ≥ 99,5 % mensual | No se ejecutó monitor sintético de 30 días en C12 | Sin dato | **No verificado en C12** | Requiere `scripts/monitor/` y una ventana real; no se simula con una corrida puntual. |
| **NFR-06** | 3 reintentos 1/2/4 s; circuito tras 5 fallos/60 s, abierto 30 s; aviso ≤ 1.000 ms | `scripts/resilience/nfr06_llm.py` con proveedor simulado que responde 503 | Esperas reales **1,009 / 2,015 / 4,007 s**; 4 llamadas en la primera operación; 5.º fallo abre el circuito; restante **29,998 s**; aviso **1,115 ms** | **Cumple** | El circuito se abre tras el quinto fallo y la tercera operación no toca al proveedor. |
| **NFR-07** | RPO ≤ 24 h; RTO ≤ 4 h | No se ejecutó simulacro de restauración en C12 | Sin dato | **No verificado en C12** | Pendiente el script de respaldo/restauración. |
| **NFR-08** | ≥ 90 % de campos; ≥ 95 % en NIT y valor | No se ejecutó el set etiquetado de 50 soportes en C12 | Sin dato | **No verificado en C12** | No se reutiliza la corrida cualitativa de C6 como si fuera exactitud medida. |
| **NFR-09** | ≥ 85 % correctas con cita; 100 % de Fundamentadas con cita; ≥ 90 % SinFundamento fuera del corpus | C12 midió latencia, no calidad, con 20 consultas. Corrida previa PL-07: 9/9 Fundamentadas con cita y 4/4 SinFundamento | C12: 6 Fundamentadas / 14 SinFundamento; recuperación léxica porque el corpus local no tiene embeddings utilizables. PL-07: 9/9 y 4/4 | **No verificado en C12** | La muestra de 30 + 10 preguntas de NFR-09 sigue pendiente. La corrida C12 no se usa como evidencia de calidad. |
| **NFR-10** | 0 fugas en 100 pruebas; TLS ≥ 1,2; AES-256 en reposo | No se ejecutó la suite de 100 pruebas de aislamiento en C12 | Sin dato | **No verificado en C12** | Existen pruebas puntuales de aislamiento y de AST MCP; no equivalen a las 100 pruebas del NFR. |
| **NFR-11** | 0 sobre-ejecuciones con 50 confirmaciones simultáneas | `scripts/concurrency/nfr11_confirmaciones.py`: Rubro con saldo para 10 Gastos de 100.000; 50 Gastos Propuestos; 50 POST simultáneos | **10 aceptadas / 40 rechazadas**; 40 con `SOBRE_EJECUCION`; saldo final **0,00**; versión **10**; 10 eventos y 10 auditorías; 0 5xx | **Cumple** | Desfase máximo de arranque 25,565 ms; P50 420,19 ms, P95 644,24 ms, P99 662,50 ms. La contención eleva la latencia por encima de NFR-01, pero no rompe la invariante. |

## 4. Corridas crudas

### 4.1 NFR-01 / NFR-04 — carga 20 RPS × 600 s

Corrida definitiva de 10 minutos (12.000 peticiones, 1 % confirmaciones):

```text
{
  "rpsObjetivo": 20.0,
  "rpsAlcanzado": 20.0,
  "p50Ms": 15.43,
  "p95Ms": 32.38,
  "p99Ms": 79.61,
  "tasa5xx": 0.0,
  "completadas": 12000,
  "objetivoSostenido": true,
  "json": "evidence\\e2\\load-nfr01-10min.json",
  "markdown": "evidence\\e2\\load-nfr01-10min.md"
}
```

Percentiles por endpoint (salida de `evidence/e2/load-nfr01-10min.md`):

| Endpoint | n | 2xx | 4xx | 5xx | P50 ms | P95 ms | P99 ms | Máx. ms |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `CONFIRMACION /api/v1/gastos/{gastoId}/confirmacion` | 120 | 120 | 0 | 0 | 87,36 | 101,92 | 107,35 | 108,18 |
| `LECTURA /api/v1/convenios` | 2.399 | 2.399 | 0 | 0 | 16,62 | 20,83 | 24,79 | 140,40 |
| `LECTURA /api/v1/convenios/{convenioId}` | 2.411 | 2.411 | 0 | 0 | 14,25 | 17,56 | 21,77 | 114,63 |
| `LECTURA /api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo` | 2.387 | 2.387 | 0 | 0 | 13,05 | 16,13 | 21,63 | 156,42 |
| `LECTURA /api/v1/gastos` | 2.288 | 2.288 | 0 | 0 | 29,21 | 36,75 | 44,90 | 155,38 |
| `LECTURA /api/v1/gastos/{gastoId}` | 2.395 | 2.395 | 0 | 0 | 15,27 | 19,15 | 24,09 | 119,03 |

La máquina **sostuvo 20 RPS durante 10 minutos completos** (600,01 s), sin 5xx
ni errores de transporte. La confirmación fue el endpoint más lento
(P95 101,92 ms), todavía por debajo de 300 ms. La corrida inicial de 60 s
(`load-nfr01.json`) dio 20,012 RPS, P95 65,62 ms y P99 82,12 ms y se conserva
como precalentamiento, no como la medición definitiva.

### 4.2 NFR-11 — 50 confirmaciones simultáneas

```text
{
  "aceptadas": 10,
  "rechazadas": 40,
  "codigos": {
    "null": 10,
    "SOBRE_EJECUCION": 40
  },
  "saldoDisponible": "0.00",
  "version": 10,
  "eventos": 10,
  "asserts": {
    "aceptadas10": true,
    "rechazadas40": true,
    "todasRechazadas409": true,
    "todasSobreEjecucion": true,
    "saldoFinalCero": true,
    "ejecutadoIgualTope": true,
    "version10": true,
    "eventos10": true,
    "auditorias10": true,
    "sin5xx": true
  }
}
```

Muestra real de rechazo:

```json
{
  "indice": 10,
  "estado": 409,
  "latenciaMs": 275.94,
  "codigo": "SOBRE_EJECUCION",
  "detalle": "El Rubro MAT solo tiene 0.00 disponible; se intentó ejecutar 100000.00"
}
```

El middleware serializa mutaciones por organización dentro del proceso; las 50
peticiones salieron con un desfase máximo de 25,565 ms y la base conservó
`ejecutado <= tope` y `version = 10`.

### 4.3 NFR-06 — 503 del proveedor simulado

```text
{
  "inicio": "2026-12-07T18:39:51.649788+00:00",
  "esperas_reintento_solicitadas_segundos": [1.0, 2.0, 4.0],
  "esperas_reales_entre_intentos_segundos": [1.009, 2.015, 4.007, 0.001],
  "marcas_tiempo_relativas_segundos": [0.0, 1.009, 3.024, 7.031, 7.032, 7.033],
  "llamadas_primera_operacion": 4,
  "duracion_primera_operacion_segundos": 7.031,
  "llamadas_despues_segunda_operacion": 5,
  "duracion_segunda_operacion_segundos": 0.001,
  "circuito_abierto": true,
  "fallos_en_ventana": 5,
  "circuito_abierto_restante_segundos": 29.998,
  "aviso_circuito_abierto_ms": 1.115,
  "eventos_evidencia": 6,
  "resultados": ["error", "error", "error", "error", "error", "circuito_abierto"],
  "evidencia": "evidence\\e2\\llm-calls.jsonl",
  "json": "evidence\\e2\\nfr06-resiliencia.json"
}
```

La primera operación hizo 1 llamada inicial + 3 reintentos; las esperas reales
medidas fueron 1,009 s, 2,015 s y 4,007 s. El quinto fallo abrió el circuito por
30 s. La siguiente llamada respondió en 1,115 ms sin tocar al proveedor.

### 4.4 NFR-02 — 20 consultas de referencia

Salida real de `--mode auto`:

```text
[
  {
    "modo": "real",
    "muestras": 20,
    "p95TotalMs": 3510.58,
    "p99TotalMs": 6520.83,
    "erroresLlm": 0,
    "degradadosLexicos": 20,
    "evaluacion": {
      "muestrasSuficientes": true,
      "p95Cumple6000": true,
      "p99Cumple10000": true,
      "sinErroresLlm": true,
      "primerTokenMedido": false
    }
  }
]
```

Contenido real de la corrida real:

| Métrica | P50 | P95 | P99 | Máx. |
| :--- | ---: | ---: | ---: | ---: |
| Total | 1.369,24 ms | 3.510,58 ms | 6.520,83 ms | 6.520,83 ms |
| Recuperación | 1.361,22 ms | 1.795,89 ms | 4.252,79 ms | 4.252,79 ms |
| Generación | 0,00 ms | 2.037,05 ms | 2.246,08 ms | 2.246,08 ms |

Estados: 6 `Fundamentada`, 14 `SinFundamento`. Los 20 casos usaron recuperación
léxica porque los Fragmentos del corpus local no tienen embeddings utilizables;
la generación con Gemini sí se ejecutó en los 6 casos Fundamentados (0 errores
LLM). El P95 de generación incluye los 14 casos sin generación con valor 0.

Corrida simulada de orquestación (sin red):

```text
[
  {
    "modo": "simulado",
    "muestras": 20,
    "p95TotalMs": 20.27,
    "p99TotalMs": 101.08,
    "erroresLlm": 0,
    "degradadosLexicos": 20,
    "evaluacion": {
      "muestrasSuficientes": true,
      "p95Cumple6000": true,
      "p99Cumple10000": true,
      "sinErroresLlm": true,
      "primerTokenMedido": false
    }
  }
]
```

La cuota gratuita **no impidió** las 20 consultas reales; por eso no se usa el
simulado como sustituto de la muestra real. El simulado se conserva como línea
base de orquestación: P95 20,27 ms.

### 4.5 NFR-09 — límite de la evidencia

La corrida C12 no mide exactitud de fundamentación: mide latencia. En esta base
local, los Fragmentos no tienen embeddings utilizables y la recuperación fue
léxica (20/20 degradados). Por eso el resultado 6/20 Fundamentadas **no** se
presenta como cumplimiento de NFR-09. La evidencia previa de PL-07 (9/9 con
cita y 4/4 SinFundamento) sigue siendo una muestra parcial frente a las 30 + 10
preguntas que exige el requisito.

## 5. Tabla comparativa para la sección 3 del informe

| Decisión de arquitectura | Meta del Entregable 1 | Resultado medido en C12 | Estado |
| :--- | :--- | :--- | :--- |
| **AD-01** Monolito modular, una API y un PostgreSQL | NFR-01, NFR-04, NFR-11 sin saltos de red | **20,00 RPS durante 600 s**; P95 32,38 ms; P99 79,61 ms; 0 % 5xx; NFR-11 10/40 | **Sostiene** la meta de NFR-01 en 10 min; falta la carga combinada con el asistente para NFR-04. |
| **AD-02** Gemini detrás de `LLMProvider` (modelo configurado `gemini-3.5-flash-lite`) | NFR-02 P95 ≤ 6 s, P99 ≤ 10 s | 20/20 consultas completas; P95 3.510,58 ms; P99 6.520,83 ms; 0 errores LLM | **P95/P99 cumplen**; primer token no medido; extracción NFR-03 no medida. |
| **AD-03** Eventos en proceso con outbox transaccional | NFR-01, NFR-04, NFR-07 sin broker | NFR-11 generó 10 eventos `GastoConfirmado` y 10 auditorías en la misma transacción; no se agregó latencia de broker | **Outbox verificado**; recuperación NFR-07 no medida. |
| **AD-04** PostgreSQL 16 + pgvector como único almacén | NFR-01, NFR-05, NFR-07, NFR-09, NFR-10 | La base sostuvo 50 ESAL / 100 Convenios / 500 Gastos y 1.200 peticiones sin 5xx; el corpus local no tiene vectores y degradó a léxico | **Almacén único sostiene la carga**; RAG vectorial y recuperación no verificados en esta corrida. |
| **AD-05** Reintentos 1/2/4 s + circuit breaker + degradación | NFR-06 | Esperas reales 1,009 / 2,015 / 4,007 s; circuito abierto tras 5 fallos, 29,998 s restantes; aviso 1,115 ms | **Cumple** la meta medida. |
| **AD-06** Bloqueo optimista por `version` | NFR-11 y NFR-01 con transacciones cortas | NFR-11: 10 aceptadas, 40 `SOBRE_EJECUCION`, saldo 0, versión 10; P95 de las 50 concurrentes 644,24 ms | **Consistencia cumple**; bajo contención extrema la latencia supera el P95 de 300 ms, aunque la mezcla de carga normal no. |
| **AD-07** Máquina de estados explícita (sin LangGraph) | NFR-02 y NFR-06 sin runtime de grafo | No se midió latencia específica del flujo en C12; NFR-06 y NFR-02 se midieron sobre sus rutas | **No medido en C12**; no se atribuye un resultado que no se tomó. |

## 6. Verificación del repositorio

```text
> .venv\Scripts\python.exe -m pytest -q
..............................s......................................... [ 63%]
..........................................                               [100%]
113 passed, 1 skipped, 1 warning in 20.13s
```

```text
> .venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!
```

```text
> .venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py --write
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
RTM regenerada: docs/specs/rtm.csv y docs/specs/rtm.md
```

```text
> .venv\Scripts\python.exe skills\arch-guard\scripts\arch_guard.py
[B1] Violaciones: 0
[B2] Violaciones: 0
[B3] Violaciones: 0
[B4] Violaciones: 0
[B5] Violaciones: 0
[B6] Violaciones: 0
OK: 0 violaciones de arquitectura.
```

No se modificaron `docs/specs/sdd/*.yaml` ni
`docs/specs/features/*.feature`.

## 7. Riesgos abiertos y límites de la evidencia

1. **NFR-01 quedó medido en su ventana de 10 minutos**: 20,00 RPS, P95 32,38 ms,
   P99 79,61 ms y 0 % 5xx durante 600 s. La corrida de 60 s es solo
   precalentamiento.
2. **NFR-04 sigue parcial.** La API sostuvo 20 RPS durante 10 min, pero no se
   ejecutó en paralelo con 2 RPS del asistente. La carga combinada de 10 minutos
   sigue pendiente.
3. **El primer token de NFR-02 no se mide.** El endpoint entrega la respuesta
   completa y luego emite etapas SSE; no hay primer token observable.
4. **El corpus local no tiene embeddings utilizables.** La recuperación fue
   léxica en las 20 consultas. Esto afecta la calidad de NFR-09 y explica el
   6/20 `Fundamentada`; no es una medición de exactitud.
5. **NFR-03, NFR-05, NFR-07, NFR-08 y NFR-10 no se midieron en C12.** No se
   declaran cumplidos. Requieren sus scripts y ventanas propias.
6. **NFR-11 con 50 concurrentes en la misma organización** eleva el P95 a
   644,24 ms. La invariante se cumple, pero la latencia bajo contención extrema
   no cumple el P95 de 300 ms de NFR-01. Es un riesgo de capacidad, no de
   consistencia.
7. **La autenticación es de prototipo por cabeceras.** Las mediciones usan
   `X-Organizacion-Id`, `X-User-Id` y `X-Rol`, no JWT.

## 8. Archivos generados

| Archivo | Contenido |
| :--- | :--- |
| `scripts/seed_carga.py` | Seed reproducible de 50 ESAL / 100 Convenios / 500 Gastos. |
| `scripts/load_test.py` | Carga async configurable, percentiles, 5xx y JSON/Markdown. |
| `scripts/concurrency/nfr11_confirmaciones.py` | 50 confirmaciones simultáneas y verificación 10/40. |
| `scripts/resilience/nfr06_llm.py` | 503 simulado, reintentos reales y circuit breaker. |
| `scripts/assistant_latency.py` | 20 consultas de referencia, P95/P99 y modo simulado. |
| `evidence/e2/carga-seed.json` | Manifiesto de la base sembrada. |
| `evidence/e2/load-nfr01.json` | Muestras completas de la carga de 60 s (precalentamiento). |
| `evidence/e2/load-nfr01.md` | Tabla de la carga de 60 s por endpoint. |
| `evidence/e2/load-nfr01-10min.json` | Muestras completas de la corrida definitiva de 10 min. |
| `evidence/e2/load-nfr01-10min.md` | Tabla de la corrida de 10 min por endpoint. |
| `evidence/e2/nfr11-concurrencia.json` | Respuestas, saldo, eventos y aserciones. |
| `evidence/e2/nfr11-concurrencia.md` | Evidencia legible de NFR-11. |
| `evidence/e2/nfr06-resiliencia.json` | Tiempos reales de reintentos y circuito. |
| `evidence/e2/nfr02-asistente.json` | 20 consultas reales y métricas. |
| `evidence/e2/nfr02-asistente.md` | Tabla de NFR-02 real. |
| `evidence/e2/nfr02-asistente-simulado.json` | Línea base simulada de orquestación. |
| `evidence/e2/nfr02-asistente-simulado.md` | Tabla de la corrida simulada. |
