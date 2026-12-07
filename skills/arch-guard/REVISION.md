# REVISION — arch-guard (C10)

- **Fecha:** 2026-12-07
- **Rama:** `entregable-2`
- **Modelo que generó la Skill:** DeepSeek V4.1 Flash 1017
- **Revisor humano:** integrante del equipo FinancIA (revisión par de la
  sesión IA)
- **Fuente de verdad aplicada:** constitución v1.1.0 (E2-02, E2-03, E2-05),
  `docs/specs/sdd/{domain-model,requirements}.yaml`, `plan.md`,
  `data-model.md`, `contracts/openapi.yaml`, `contracts/mcp-tools.md` y
  `docs/e2/DECISIONES.md` (AD-01).
- **Naturaleza:** verificador determinista, sin LLM y sin ejecutar la
  aplicación. El código de la Skill es
  `skills/arch-guard/scripts/arch_guard.py`; las reglas están descritas en
  `skills/arch-guard/SKILL.md`.

## 1. Decisiones de alcance tomadas con revisión humana

Antes de escribir la Skill se ejecutó el análisis sobre el repo real y se
encontraron contradicciones entre las reglas literales y el código existente.
Se preguntó y se cerraron estas decisiones:

1. **B2:** se prohíbe que un router importe `infrastructure` de un contexto;
   se permite `api/composition.py` y `shared.infrastructure`. Los ocho routers
   que importaban repositorios o modelos se refactorizaron a fábricas de
   composición.
2. **B3:** el SDK del LLM solo vive en adaptadores de `infrastructure` de
   contextos que declaran el puerto `LLMProvider` (`asistencia_ia` y
   `asesoria_normativa`). Nunca en `domain`, `application`, `api`, `shared` ni
   MCP.
3. **B5:** se implementaron los tres endpoints que el contrato exigía y el
   código no tenía: `GET /api/v1/salud`, `GET /api/v1/listo` y
   `POST /api/v1/gastos/{gastoId}/extraccion` (202). No se modificó el
   contrato.
4. **B6:** son tablas de negocio las de `data-model.md` menos las globales o
   técnicas (`organizaciones`, `documentos_fuente`, `fragmentos`,
   `idempotency_keys`, `outbox_eventos`, `eventos_consumidos`). Las tablas
   hijas pueden filtrar por la FK de su padre tenant.

Estas decisiones no crean requisitos ni umbrales: solo acotan la verificación
de E2-03, NFR-10, RF-12 y AD-01.

## 2. Informe de revisión humana de la primera versión

La primera versión de la Skill **no se aceptó tal cual**. Estos fueron los
defectos reales y cómo se corrigieron:

| # | Defecto de la primera versión | Tipo | Cómo se detectó | Corrección |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `_modulo_a_path()` construía `financia/api/routers/...` sin el prefijo `src/`, por lo que no abría ningún router y B5 reportó **29 endpoints del contrato sin implementación**, todos falsos positivos. | Falso positivo masivo | Primera ejecución real sobre el repo: B5 = 29 y el listado incluía endpoints que sí existían (`GET /api/v1/donantes`, etc.). | Se corrigió la ruta base a `root / "src" / ...`. La siguiente ejecución redujo B5 a los 4 desajustes reales de `/salud` y `/listo`. |
| 2 | B5 comparaba solo rutas, no método HTTP. Un `GET` nuevo sobre una ruta existente habría pasado inadvertido. | Regla demasiado laxa | Revisión del AST: el contrato devuelve `(método, ruta)` y el código solo guardaba `ruta`. | Se cambió el conjunto a `set[tuple[str, str]]` y M2 verifica `GET /api/v1/donantes/mutacion-m2`. |
| 3 | B5 montaba `/salud` y `/listo` en la raíz, pero el OpenAPI las declara bajo el servidor global `/api/v1`. El guardián lo detectó como 4 violaciones reales (2 del contrato sin código + 2 del código sin contrato). | Verdadero positivo | Ejecución tras corregir el parser de routers. | No se relajó la regla: se corrigió el código con `salud.router_api` incluido con `prefix="/api/v1"`. B5 quedó en 0. |
| 4 | En B6, `_nombres_seleccionados()` solo reconocía `select(X)` cuando la llamada era la base. Al evaluar la cadena externa `select(X).where(...).order_by(...)`, devolvía una lista vacía y la regla de consultas **no verificaba nada**; solo quedaba la comprobación de columna. | Regla demasiado laxa | Revisión del AST antes de aceptar el 0 de B6. Se probó una mutación adicional M3-bis que elimina el filtro de organización de `DonanteSqlAlchemyRepository.listar`; con el defecto no fallaba. | Se añadió `_select_base()`, que desciende por la cadena hasta el `select(...)` original. M3-bis ahora falla con `B6 ... consulta de lectura sin filtro de organización sobre donantes`. |
| 5 | B6 exigía `organizacion_id` directo en toda lectura. Eso habría marcado como violación lecturas hijas legítimas (`soportes` por `gasto_id`, `propuesta_campos` por `propuesta_id`, `lineas_informe` por `informe_id`, `citas` por `consulta_id`). | Falso positivo | Revisión de las consultas reales de `infrastructure` y `composition.py` antes de ejecutar. | Se permitió el filtro por FK de padre tenant, documentado en `SKILL.md`. M3 sigue fallando por la columna; M3-bis falla por la consulta raíz. |
| 6 | B3 con una comparación ingenua `modulo.startswith("google.genai")` no detectaba `from google import genai`, que es la forma usada por los adaptadores reales. | Regla demasiado laxa | Revisión de los imports reales de `gemini_provider.py`, `generacion.py` y `embeddings.py`. | `_imported_modules()` expande `from google import genai` a `google.genai`; `_es_sdk_llm()` compara prefijos completos. |
| 7 | B3/B4 emitían una violación por cada nombre importado (`from sqlalchemy import select, text` producía tres líneas en la misma sentencia). | Ruido / falso positivo duplicado | Revisión de la salida de las mutaciones M4. | Se corta el bucle tras la primera coincidencia por sentencia de importación. |

**Conclusión de la revisión:** la primera versión no era confiable ni por
exceso (29 falsos positivos de B5) ni por defecto (B5 sin método y B6 sin
consultas). Las mutaciones M1–M4 y M3-bis se ejecutaron después de las
correcciones y son la evidencia de aceptación.

## 3. Verificación sobre el repo real

Comando:

```bash
.venv/Scripts/python.exe skills/arch-guard/scripts/arch_guard.py
```

Salida real:

```text
arch-guard — C:\Users\laura\OneDrive\Datos adjuntos\Documentos\Diego\Financ-IA

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 0
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 0
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 0
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 0

OK: 0 violaciones de arquitectura.
```

Salida JSON (resumen):

```json
{
  "resumen": {"B1": 0, "B2": 0, "B3": 0, "B4": 0, "B5": 0, "B6": 0},
  "total": 0,
  "violaciones": []
}
```

## 4. Pruebas de mutación

Cada mutación se aplicó sobre una copia limpia en
`C:\Users\laura\AppData\Local\Temp\opencode\arch-guard-mutaciones\`. La Skill
se ejecutó con `--root` apuntando a la copia. Los comandos se ejecutaron con
`.venv/Scripts/python.exe` y `PYTHONIOENCODING=utf-8`.

### M1 — import cruzado entre contextos: B1 debe fallar

Mutación: se añadió en
`rendicion_cuentas/domain/informe_ejecucion.py` el import
`from financia.contexts.gestion_fondos.domain.convenio import Convenio`.

Salida real (`exit 1`):

```text
arch-guard — C:\Users\laura\AppData\Local\Temp\opencode\arch-guard-mutaciones\m1

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 1
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 0
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 0
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 0

B1 src/financia/contexts/rendicion_cuentas/domain/informe_ejecucion.py:86 rendicion_cuentas importa domain de gestion_fondos: financia.contexts.gestion_fondos.domain.convenio

TOTAL: 1 violaciones
```

### M2 — endpoint sin contrato: B5 debe fallar

Mutación: se añadió en `api/routers/donantes.py` el endpoint
`@router.get("/mutacion-m2")` sin entrada en OpenAPI.

Salida real (`exit 1`):

```text
arch-guard — C:\Users\laura\AppData\Local\Temp\opencode\arch-guard-mutaciones\m2

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 0
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 0
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 1
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 0

B5 src/financia/api/routers/donantes.py:112 endpoint implementado sin contrato: GET /api/v1/donantes/mutacion-m2

TOTAL: 1 violaciones
```

### M3 — tabla sin `organizacion_id`: B6 debe fallar

Mutación: se eliminó la columna `organizacion_id` de `GastoModel`
(tabla `gastos`, la primera de las dos apariciones en el archivo de modelos).

Salida real (`exit 1`):

```text
arch-guard — C:\Users\laura\AppData\Local\Temp\opencode\arch-guard-mutaciones\m3

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 0
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 0
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 0
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 1

B6 src/financia/contexts/ejecucion_gastos/infrastructure/models.py:31 la tabla de negocio gastos no declara la columna organizacion_id

TOTAL: 1 violaciones
```

### M4 — MCP importa SQLAlchemy: B4 debe fallar

Mutación: se añadió `from sqlalchemy import select` a
`src/financia_mcp/server.py`.

Salida real (`exit 1`):

```text
arch-guard — C:\Users\laura\AppData\Local\Temp\opencode\arch-guard-mutaciones\m4

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 0
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 1
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 0
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 0

B4 src/financia_mcp/server.py:87 el servidor MCP no puede acceder al negocio por infrastructure ni por base de datos: sqlalchemy

TOTAL: 1 violaciones
```

### M3-bis — consulta sin filtro de organización: B6 debe fallar

Mutación adicional de control (no exigida por la misión, pero necesaria para
demostrar que B6 no solo mira la columna): se eliminó
`.where(DonanteModel.organizacion_id == organizacion_id)` de
`DonanteSqlAlchemyRepository.listar`.

Salida real (`exit 1`):

```text
arch-guard — C:\Users\laura\AppData\Local\Temp\opencode\arch-guard-mutaciones\m3b-consulta

[B1] Ningún contexto importa domain ni application de otro contexto. Violaciones: 0
[B2] Ningún router de api importa infrastructure de un contexto. Violaciones: 0
[B3] El SDK del LLM solo se importa en adaptadores de infrastructure. Violaciones: 0
[B4] El servidor MCP no importa SQLAlchemy ni infrastructure de contextos. Violaciones: 0
[B5] Endpoints OpenAPI y herramientas MCP coinciden con el código. Violaciones: 0
[B6] Toda tabla de negocio tiene organizacion_id y sus lecturas lo filtran. Violaciones: 1

B6 src/financia/contexts/gestion_fondos/infrastructure/repositories.py:101 consulta de lectura sin filtro de organización sobre donantes

TOTAL: 1 violaciones
```

## 5. Riesgos abiertos

- El análisis es estático: un import dinámico o un endpoint registrado en
  tiempo de ejecución no se detecta.
- B3 confina el SDK por contexto y capa, pero no distingue dos adaptadores del
  mismo contexto.
- B6 verifica presencia de `organizacion_id` y filtro en la consulta; no
  sustituye la prueba de aislamiento NFR-10 ni las políticas RLS de
  PostgreSQL.
- B5 exige contrato primero: un endpoint nuevo debe entrar al OpenAPI antes
  que al código (E2-02).
