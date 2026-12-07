---
name: arch-guard
description: >
  Auditor determinista de arquitectura del prototipo FinancIA. Verifica las
  reglas B1–B6 (fronteras entre bounded contexts, routers sin infraestructura,
  SDK del LLM confinado, MCP sin SQLAlchemy, contrato OpenAPI/MCP completo y
  aislamiento por organizacion_id) sobre el código real. No usa IA ni ejecuta
  la aplicación. Ejecutar:
  .venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py
---

# arch-guard — Guardián de arquitectura

Verificador determinista y externo al modelo que generó el código. Todas las
reglas se comprueban con análisis estático de AST, OpenAPI, el contrato MCP y
`data-model.md`; no hay llamadas a un LLM ni acceso a red.

## Cuándo usarlo

- Antes de cada commit que toque `src/financia/` o `src/financia_mcp/`.
- Después de mover un caso de uso, un repositorio o un adaptador.
- Antes de declarar cumplida la frontera E2-03 o el aislamiento NFR-10.
- En CI, junto con `pytest` y `rtm-audit`.

## Entrada

- `src/financia/**/*.py` (contextos, API, shared).
- `src/financia_mcp/**/*.py` (servidor MCP).
- `specs/007-prototipo-financia/contracts/openapi.yaml`.
- `specs/007-prototipo-financia/contracts/mcp-tools.md`.
- `specs/007-prototipo-financia/data-model.md`.

## Reglas

| Regla | Verifica | Alcance |
| :--- | :--- | :--- |
| **B1** | Ningún contexto importa `domain` ni `application` de otro contexto. El cruce solo ocurre por puertos en `application` y adaptadores en `infrastructure`. | `src/financia/contexts/<ctx>` |
| **B2** | Ningún router de `api` importa `infrastructure` de un contexto. La composición vive en `api/composition.py`; `shared.infrastructure` sí está permitido (configuración, logging, motor de base de datos). | `src/financia/api/routers/**` |
| **B3** | El SDK del LLM (`google-genai`, `google.generativeai`, OpenAI, Anthropic, etc.) solo se importa desde adaptadores de `infrastructure` de contextos que declaran el puerto `LLMProvider`. Nunca desde `domain`, `application`, `api`, `shared` ni el servidor MCP. | `src/financia/**` |
| **B4** | `src/financia_mcp` no importa SQLAlchemy ni ningún driver de PostgreSQL (`asyncpg`, `psycopg`) ni `infrastructure` de un contexto. El agente solo actúa por HTTP/MCP. | `src/financia_mcp/**` |
| **B5** | Todo endpoint de `contracts/openapi.yaml` existe en el código y todo endpoint del código está en el contrato; igual para las cinco herramientas MCP de `contracts/mcp-tools.md`. Se comparan método HTTP + ruta, no solo rutas. | `api/routers/**` + contratos |
| **B6** | Toda tabla de negocio de `data-model.md` declara `organizacion_id`, y las consultas de lectura de `infrastructure` y `api/composition.py` lo filtran. Las tablas hijas pueden filtrar por la FK de su padre tenant (`convenio_id`, `gasto_id`, `propuesta_id`, `informe_id`, `consulta_id`). | modelos ORM + consultas |

### Excepciones explícitas de B6

No son tablas de negocio con tenant, por diseño y no por conveniencia:

- `organizaciones`: es la raíz del tenant.
- `documentos_fuente` y `fragmentos`: catálogo normativo global y versionado.
- `idempotency_keys`, `outbox_eventos`, `eventos_consumidos`: infraestructura
  técnica transversal.

Los serializadores reciben agregados ya filtrados por los repositorios; B6
audita la capa que consulta la base (`infrastructure` y `composition`).

## Uso

```bash
# Auditoría del repositorio actual:
.venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py

# Salida JSON para CI o pipelines:
.venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py --json

# Auditar una copia (mutaciones M1–M4 de REVISION.md):
.venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py --root /ruta/a/copia
```

En Linux/macOS el intérprete es `.venv/bin/python`.

## Salida

- Reporte legible con `regla archivo:línea mensaje` y un resumen por regla.
- `--json`: objeto con `raiz`, `reglas`, `resumen`, `total` y `violaciones`.
- Código de salida `0` si no hay violaciones, `1` si hay al menos una y `2` si
  falta un contrato o no se puede analizar el árbol.

## Límites conocidos

- No resuelve imports dinámicos (`importlib.import_module`).
- B3 confina el SDK por contexto y capa; no distingue entre dos adaptadores del
  mismo contexto.
- B6 no valida tipos de columna ni políticas RLS: verifica presencia de
  `organizacion_id` y filtro en la consulta.
- B5 exige que el código y los contratos estén sincronizados; un endpoint
  legítimamente nuevo debe entrar primero al contrato (E2-02).

## Evidencia

Las pruebas de mutación M1–M4 y el informe de revisión humana están en
`skills/arch-guard/REVISION.md`.
