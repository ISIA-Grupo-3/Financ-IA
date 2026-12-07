# Evidencia PL-05 — API de los casos de uso centrales (C5)

**Fecha:** 2026-12-07
**Rama:** `entregable-2`
**Alcance:** RF-01, RF-02, RF-06, RF-07, RF-13, RF-14, RF-15; NFR-10 y NFR-11.

## 1. Comandos ejecutados y salida real

### 1.1 Suite completa

```text
> .venv\Scripts\python.exe -m pytest -q
..................................................................       [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\laura\OneDrive\Datos adjuntos\Documentos\Diego\Financ-IA\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
67 passed, 1 warning in 20.74s
```

La suite incluye `tests/concurrency/test_nfr11_confirmaciones.py`, que lanza 50
confirmaciones simultáneas con `asyncio.gather` y verifica exactamente 10
respuestas 200 y 40 respuestas 409 con `SOBRE_EJECUCION`, saldo final
`10000000.00`, versión 10 y 10 eventos `GastoConfirmado` en el outbox.

### 1.2 Lint

```text
> .venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!
```

### 1.3 Auditoría determinista SDD/BDD

```text
> .venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py

Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
```

### 1.4 `/docs` en un proceso real

Se levantó `uvicorn financia.main:app` en `127.0.0.1:8010` y se consultó la
documentación:

```text
docs_status=200
docs_has_swagger=True
openapi_paths=/health,/ready,/api/v1/donantes,/api/v1/donantes/{donanteId},/api/v1/convenios,/api/v1/convenios/{convenioId},/api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo,/api/v1/gastos,/api/v1/gastos/{gastoId},/api/v1/gastos/{gastoId}/confirmacion,/api/v1/gastos/{gastoId}/anulacion,/api/v1/auditoria,/api/v1/auditoria/{registroId}
```

### 1.5 Fuente de verdad intacta

```text
> git diff --name-only -- docs/specs/sdd docs/specs/features
(vacío)
```

## 2. Cobertura de la misión

| Requisito | Endpoint / mecanismo | Prueba |
| :--- | :--- | :--- |
| RF-01 | `POST/GET /api/v1/donantes` | `tests/integration/test_c5_donantes_convenios.py` |
| RF-02 | `POST/GET /api/v1/convenios`, saldo por Rubro | `tests/integration/test_c5_donantes_convenios.py` |
| RF-06 | `POST /api/v1/gastos/{id}/confirmacion` | `tests/integration/test_c5_confirmacion.py` |
| RF-07 | Validación de vigencia y sobre-ejecución | `tests/integration/test_c5_invariantes.py` |
| RF-13 | `GET /api/v1/auditoria`, `GET /api/v1/auditoria/{id}` | `tests/integration/test_c5_auditoria_isolation.py` |
| RF-14 | `POST /api/v1/gastos/{id}/anulacion` | `tests/integration/test_c5_invariantes.py` |
| RF-15 | Límite administrativo | `tests/integration/test_c5_invariantes.py` |
| NFR-10 | Filtro por `organizacion_id` y prueba entre organizaciones | `tests/integration/test_c5_auditoria_isolation.py` |
| NFR-11 | 50 confirmaciones, 10 aceptadas / 40 rechazadas | `tests/concurrency/test_nfr11_confirmaciones.py` |

## 3. Notas de implementación

- La sesión de base de datos es por request. `AuditoriaMiddleware` serializa las
  mutaciones por organización en el proceso, anexa el `RegistroAuditoria` y
  confirma la transacción junto con el cambio de negocio y el outbox.
- La Confirmación usa la columna `version` del Convenio (AD-06). El adaptador de
  composición reintenta hasta 3 veces con backoff 10/20/40 ms si otra instancia
  provoca `CONFLICTO_CONCURRENCIA`.
- El agente se identifica con el token de servicio y recibe scopes de lectura y
  `gastos:propose`; `gastos:write` queda reservado a humanos.
- La idempotencia se guarda en `shared.idempotency_keys` con hash del cuerpo.
  Una repetición idéntica devuelve la respuesta original; un cuerpo distinto
  devuelve 409 `RECURSO_DUPLICADO`.
- El contrato define `POST /gastos` como multipart con el soporte en la misma
  petición; se interpretó "crear desde soporte ya cargado" como el archivo ya
  recibido por ese endpoint, sin inventar una ruta adicional.
