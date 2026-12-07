# Evidencia E2 — PL-03: esqueleto ejecutable del sistema (C3)

- **Fecha:** 2026-12-06
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Modelo:** DeepSeek V4.1 Flash 1017
- **Alcance:** infraestructura ejecutable C3, sin lógica de negocio.
- **Fuente de verdad:** constitución v1.1.0, `docs/specs/sdd/*.yaml`,
  `specs/007-prototipo-financia/{plan.md,data-model.md,contracts/,tasks.md}` y
  `docs/e2/DECISIONES.md` (AD-01..AD-06).
- **Revisión humana:** el responsable del repositorio revisa este diff y esta
  evidencia antes de integrar la rama. La sesión no declara aprobación humana
  que no haya ocurrido.

## 1. Qué se generó

| Área | Artefactos |
| :--- | :--- |
| Estructura | `src/financia/{api,contexts,shared}`, `src/financia_mcp/`, `web/`, `tests/`, `scripts/`, `corpus/`, `skills/` y `__init__.py` en paquetes. |
| Configuración | `src/financia/shared/infrastructure/config.py` con `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `FINANCIA_SERVICE_TOKEN`, `LOG_LEVEL`, `RAG_UMBRAL=0.75`. |
| Observabilidad | `logging.py` (JSON con structlog), `redaction.py` (PII/contenido) y `middleware.py` (`request_id`, `trace_id`, latencia, método, ruta y status). |
| Errores | `api/errors.py` con Problem Details RFC 9457, `codigo`, `request_id`, `trace_id` y cinco códigos de negocio. |
| Sondas | `GET /health` (proceso vivo) y `GET /ready` (PostgreSQL + pgvector). |
| Contenedores | `docker-compose.yml` con `db`, `api`, `mcp` y `web`; `Dockerfile.api`, `Dockerfile.mcp`, `Dockerfile.web`, `.dockerignore`, `infra/postgres/init.sql`. |
| Entorno | `.env.example` completo y `.env` local ignorado por git. |
| Pruebas/scripts | `tests/test_smoke.py`, `tests/conftest.py`, `scripts/wait_for_db.py` y `scripts/seed.py` vacío. |
| Contrato | `specs/007-prototipo-financia/contracts/openapi.yaml`: se añadieron `/health`, `/ready`, `DEPENDENCIA_NO_DISPONIBLE` y `ERROR_INTERNO`. |

No se implementó lógica de negocio, endpoints de RF, tablas, agregados,
migraciones ni herramientas MCP.

## 2. Comandos ejecutados y salida real

### 2.1 `docker compose up --build -d`

Resultado final del build y arranque:

```text
 Image financia-web Built
 Image financia-api Built
 Image financia-mcp Built
 Volume financia_financia_db Created
 Network financia_default Created
 Container financia-db-1 Started
 Container financia-db-1 Healthy
 Container financia-api-1 Started
 Container financia-api-1 Healthy
 Container financia-web-1 Started
 Container financia-mcp-1 Started
```

La salida completa del build se capturó en la sesión; incluyó la instalación de
`fastapi`, `uvicorn`, `sqlalchemy`, `asyncpg`, `pydantic-settings`, `structlog`,
`httpx` y `mcp`, y el build de Vite con 31 módulos.

### 2.2 `docker compose ps`

```text
NAME             IMAGE                    COMMAND                  SERVICE   CREATED          STATUS                    PORTS
financia-api-1   financia-api             "sh -c 'python scrip…"   api       19 seconds ago   Up 12 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
financia-db-1    pgvector/pgvector:pg16   "docker-entrypoint.s…"   db        19 seconds ago   Up 18 seconds (healthy)   0.0.0.0:5432->5432/tcp, [::]:5432->5432/tcp
financia-mcp-1   financia-mcp             "python -m financia_…"   mcp       19 seconds ago   Up 6 seconds (healthy)    0.0.0.0:9000->9000/tcp, [::]:9000->9000/tcp
financia-web-1   financia-web             "/docker-entrypoint.…"   web       19 seconds ago   Up 6 seconds (healthy)    0.0.0.0:8080->80/tcp, [::]:8080->80/tcp
```

### 2.3 Sondas

```text
HEALTH: {"estado":"ok"}
READY: {"estado":"listo","baseDatos":"ok","pgvector":"ok"}
```

`/ready` ejecuta `SELECT 1` y comprueba
`SELECT extversion FROM pg_extension WHERE extname = 'vector'`.

### 2.4 `docker compose logs api --tail 30` (extracto)

```json
{"method": "GET", "path": "/health", "status_code": 200, "latency_ms": 0.62, "request_id": "9696681071de46b982b355b7db1ca05c", "trace_id": "f60f8d68a5084c7da7f542243f3f5c7a", "event": "http_request", "level": "info", "timestamp": "2026-12-07T03:20:35.896289Z"}
{"method": "GET", "path": "/ready", "status_code": 200, "latency_ms": 34.0, "request_id": "91c829608bb84a37bc7801b1a9c82d34", "trace_id": "03793d91359e4c0c86f92fad324d0306", "event": "http_request", "level": "info", "timestamp": "2026-12-07T03:20:36.139186Z"}
```

No se registran cuerpos, cabeceras de autorización, query string ni contenido de
documentos.

### 2.5 `pytest tests/test_smoke.py -q`

```text
...                                                                      [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  ... StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
3 passed, 1 warning in 2.98s
```

Las tres pruebas verifican NFR-05: `/health`, `/ready` y Problem Details en una
ruta inexistente.

### 2.6 Contrato OpenAPI

```text
3.1.0 21 True True
dict_keys(['estado', 'baseDatos', 'pgvector'])
```

### 2.7 `rtm-audit`

```text
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
```

`git diff --name-only -- docs/specs/sdd docs/specs/features` no produjo salida:
no se modificaron los YAML ni los `.feature`.

### 2.8 `docker compose down`

```text
Container financia-web-1 Removed
Container financia-mcp-1 Removed
Container financia-api-1 Removed
Container financia-db-1 Removed
Network financia_default Removed
```

`docker compose ps` posterior no muestra contenedores.

## 3. Resultado de la revisión

- **Infraestructura:** PASS. Cuatro servicios levantan y quedan `healthy`.
- **Sondas:** PASS. `/health` y `/ready` responden con los esquemas acordados.
- **Observabilidad:** PASS. Log JSON con `request_id` y `trace_id`; sin PII.
- **Errores:** PASS. Problem Details centralizado con código de dominio.
- **Pruebas:** PASS. 3/3 pruebas de humo.
- **Gobernanza:** PASS. `rtm-audit` con 0 errores y SDD/features intactos.
- **Límite de alcance:** no hay RF implementados en C3; la cobertura funcional
  empieza en US1.
- **Riesgo abierto:** `StarletteDeprecationWarning` por `httpx` en
  `TestClient`; no afecta el resultado y se resolverá al actualizar el cliente
  de pruebas en una tarea de Polish.
