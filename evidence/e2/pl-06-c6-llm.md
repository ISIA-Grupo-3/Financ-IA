# PL-06 — C6: extracción asistida con Gemini, sin confirmar

**Fecha:** 2026-12-07
**Rama:** `entregable-2`
**Alcance:** puerto `LLMProvider`, adaptadores Gemini/simulado, extracción
multimodal validada, caché por SHA-256, resiliencia NFR-06, `POST /soportes` y
`POST /gastos/{gastoId}/propuesta`.
**Fuente de verdad:** `.specify/memory/constitution.md`,
`docs/specs/sdd/{domain-model,requirements}.yaml`,
`specs/007-prototipo-financia/{plan,data-model}.md`,
`specs/007-prototipo-financia/contracts/openapi.yaml` y
`docs/e2/DECISIONES.md` (AD-02, AD-05).

## 1. Decisión de contrato previa al código (E2-02)

La misión pide `POST /soportes` y `POST /gastos/{id}/propuesta`, mientras el
OpenAPI versionado solo tenía `POST /gastos` (multipart) y
`POST /gastos/{gastoId}/extraccion`. Se actualizó primero
`contracts/openapi.yaml`:

- se agregó `/soportes` con la misma carga multipart validada de RF-03;
- se agregó `/gastos/{gastoId}/propuesta` con respuesta
  `PropuestaExtraccion` y errores `409`, `422` y `503 LLM_NO_DISPONIBLE`;
- se conservaron las rutas previas para no romper C5;
- `CampoExtraido` incorpora `requiereRevision` (umbral 0,80 del escenario
  RF-04 de `asistencia_ia.feature`) y `PropuestaExtraccion` incorpora
  `convenioNombre`, `rubroCodigo`, `rubroNombre` y `desdeCache`.

Validación del contrato:

```text
$ .venv\Scripts\python.exe -c "import yaml; d=yaml.safe_load(open('specs/007-prototipo-financia/contracts/openapi.yaml', encoding='utf-8')); print('openapi', d['openapi'], 'paths', len(d['paths'])); print('/soportes' in d['paths'], '/gastos/{gastoId}/propuesta' in d['paths'])"
openapi 3.1.0 paths 23
True True
```

## 2. Prompt versionado

- Archivo: `prompts/extract_v1.md`.
- Versión de negocio: `extraccion@1.0.0`.
- SHA-256 calculado en ejecución:
  `07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71`.
- La Propuesta guarda `modelo` y `versionPrompt` (INV-PRO-01). El hash del
  prompt se registra en cada línea de `evidence/e2/llm-calls.jsonl` y en la
  caché; no se creó una columna nueva en la base.

## 3. Verificación de la suite

```text
$ .venv\Scripts\python.exe -m pytest -q
........................s............................................... [ 87%]
..........                                                               [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\laura\OneDrive\Datos adjuntos\Documentos\Diego\Financ-IA\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
SKIPPED [1] tests\integration\test_c6_llm_real.py:48: Prueba real desactivada: requiere RUN_LLM_TESTS=1 y GEMINI_API_KEY con cuota.
81 passed, 1 skipped, 1 warning in 12.56s
```

La prueba real se intentó ejecutar con `RUN_LLM_TESTS=1`; se omitió porque
`.env` no tiene `GEMINI_API_KEY` (no hay cuota disponible en esta sesión):

```text
$ $env:RUN_LLM_TESTS='1'; .venv\Scripts\python.exe -m pytest -q tests/integration/test_c6_llm_real.py
s                                                                        [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\integration\test_c6_llm_real.py:48: Prueba real desactivada: requiere RUN_LLM_TESTS=1 y GEMINI_API_KEY con cuota.
1 skipped in 0.04s
```

## 4. Verificación NFR-06 real y medible

```text
$ .venv\Scripts\python.exe scripts/resilience/nfr06_llm.py
{
  "esperas_reintento_segundos": [
    1.0,
    2.0,
    4.0
  ],
  "llamadas_primera_operacion": 4,
  "duracion_primera_operacion_segundos": 7.023,
  "llamadas_despues_segunda_operacion": 5,
  "duracion_segunda_operacion_segundos": 0.001,
  "circuito_abierto": true,
  "fallos_en_ventana": 5,
  "aviso_circuito_abierto_ms": 0.921,
  "eventos_evidencia": 6,
  "resultados": [
    "error",
    "error",
    "error",
    "error",
    "error",
    "circuito_abierto"
  ],
  "evidencia": "evidence\\e2\\llm-calls.jsonl"
}
```

Interpretación: la primera operación hizo 4 llamadas (inicial + 3 reintentos)
con esperas reales de 1, 2 y 4 s; el quinto fallo de la segunda operación abrió
el circuito; la tercera operación avisó en 0,921 ms sin tocar al proveedor.

## 5. Contenido de `evidence/e2/llm-calls.jsonl`

```json
{"ts":"2026-12-07T14:36:15.111594+00:00","proveedor":"simulado-503","modelo":"simulado-503","version_prompt":"extraccion@1.0.0","prompt_hash":"07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71","archivo_sha256":"9a1de314a33b186ac524cfff02c22a099a5bb9e0485c6ebeb20d168b53d6b233","content_type":"application/pdf","tamano_bytes":24,"intento":1,"intentos_totales":4,"intento_validacion":null,"latencia_ms":0.05,"resultado":"error","codigo_error":"ProveedorNoDisponibleError","tokens_entrada":null,"tokens_salida":null}
{"ts":"2026-12-07T14:36:16.122339+00:00","proveedor":"simulado-503","modelo":"simulado-503","version_prompt":"extraccion@1.0.0","prompt_hash":"07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71","archivo_sha256":"9a1de314a33b186ac524cfff02c22a099a5bb9e0485c6ebeb20d168b53d6b233","content_type":"application/pdf","tamano_bytes":24,"intento":2,"intentos_totales":4,"intento_validacion":null,"latencia_ms":0.07,"resultado":"error","codigo_error":"ProveedorNoDisponibleError","tokens_entrada":null,"tokens_salida":null}
{"ts":"2026-12-07T14:36:18.132030+00:00","proveedor":"simulado-503","modelo":"simulado-503","version_prompt":"extraccion@1.0.0","prompt_hash":"07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71","archivo_sha256":"9a1de314a33b186ac524cfff02c22a099a5bb9e0485c6ebeb20d168b53d6b233","content_type":"application/pdf","tamano_bytes":24,"intento":3,"intentos_totales":4,"intento_validacion":null,"latencia_ms":0.03,"resultado":"error","codigo_error":"ProveedorNoDisponibleError","tokens_entrada":null,"tokens_salida":null}
{"ts":"2026-12-07T14:36:22.134069+00:00","proveedor":"simulado-503","modelo":"simulado-503","version_prompt":"extraccion@1.0.0","prompt_hash":"07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71","archivo_sha256":"9a1de314a33b186ac524cfff02c22a099a5bb9e0485c6ebeb20d168b53d6b233","content_type":"application/pdf","tamano_bytes":24,"intento":4,"intentos_totales":4,"intento_validacion":null,"latencia_ms":0.04,"resultado":"error","codigo_error":"ProveedorNoDisponibleError","tokens_entrada":null,"tokens_salida":null}
{"ts":"2026-12-07T14:36:22.134914+00:00","proveedor":"simulado-503","modelo":"simulado-503","version_prompt":"extraccion@1.0.0","prompt_hash":"07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71","archivo_sha256":"9a1de314a33b186ac524cfff02c22a099a5bb9e0485c6ebeb20d168b53d6b233","content_type":"application/pdf","tamano_bytes":24,"intento":1,"intentos_totales":4,"intento_validacion":null,"latencia_ms":0.04,"resultado":"error","codigo_error":"ProveedorNoDisponibleError","tokens_entrada":null,"tokens_salida":null}
{"ts":"2026-12-07T14:36:22.135692+00:00","proveedor":"simulado-503","modelo":"simulado-503","version_prompt":"extraccion@1.0.0","prompt_hash":"07b32040bddcf01e223d77f9f9e9f39b741c4f1d4b978030dfe6d5f27b8ded71","archivo_sha256":"9a1de314a33b186ac524cfff02c22a099a5bb9e0485c6ebeb20d168b53d6b233","content_type":"application/pdf","tamano_bytes":24,"intento":1,"intentos_totales":4,"intento_validacion":null,"latencia_ms":0.0,"resultado":"circuito_abierto","codigo_error":"CircuitoAbiertoError","tokens_entrada":null,"tokens_salida":null}
```

## 6. Calidad y auditoría

```text
$ .venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!
```

```text
$ .venv\Scripts\python.exe .claude/skills/rtm-audit/scripts/rtm_audit.py --write
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
RTM regenerada: docs/specs/rtm.csv y docs/specs/rtm.md
```

No se modificaron `docs/specs/sdd/*.yaml` ni `docs/specs/features/*.feature`.

## 7. Cobertura

| Requisito | Evidencia |
| :--- | :--- |
| RF-03 | `POST /soportes`, `POST /gastos`; `tests/integration/test_c6_soportes_propuesta.py` (tipo, tamaño, Gasto Propuesto). |
| RF-04 | `GeminiAdapter`, `SimulatedAdapter`, `ExtraccionSoportada`; pruebas de cinco campos, confianza, JSON inválido con corrección y fixtures PDF/JPG/PNG. |
| RF-05 | `ProponerImputacion`; prueba con Convenio/Rubro y saldo resultante `5500000.00`, Gasto Propuesto y saldo intacto. |
| INV-PRO-01 | `PropuestaExtraccion` guarda `modelo` y `versionPrompt`; inmutable; campos con `Confianza`. |
| NFR-06 | `tests/resilience/test_nfr06_llm.py`, `test_nfr06_api_avisa_menos_de_1s_con_circuito_abierto` y `scripts/resilience/nfr06_llm.py`. |

## 8. Riesgos abiertos

1. La prueba real con Gemini no se ejecutó por falta de `GEMINI_API_KEY`/cuota.
2. `POST /soportes` conserva la misma firma multipart de `POST /gastos` porque
   `data-model.md` exige `soportes.gasto_id` no nulo; no es posible un Soporte
   huérfano sin cambiar el modelo.
3. La selección de Rubro es determinista y no usa un modelo de clasificación:
   respeta el Rubro ya indicado en el Gasto; si no existe, elige el primero con
   saldo suficiente. El SDD no define otro algoritmo.
