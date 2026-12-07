# PL-10 — Guardián de arquitectura arch-guard (C10)

- **Fecha:** 2026-12-07
- **Rama:** `entregable-2`
- **Misión:** C10 — primera Skill nueva de arquitectura: `skills/arch-guard/`
  con `SKILL.md` y `scripts/arch_guard.py`, determinista y sin LLM.
- **Fuente de verdad aplicada:** constitución v1.1.0 (E2-02, E2-03, E2-05),
  `domain-model.yaml`, `requirements.yaml`, `plan.md`, `data-model.md`,
  `contracts/openapi.yaml`, `contracts/mcp-tools.md`, `docs/e2/DECISIONES.md`
  (AD-01, AD-02, AD-06).
- **Requisitos que ayuda a verificar:** E2-02 (contratos primero), E2-03
  (fronteras y MCP sin base de datos), RF-12 (cinco herramientas MCP),
  NFR-10 (aislamiento por organización) y las invariantes de agregado que
  dependen de `organizacion_id`.

## 1. Reglas implementadas

| Regla | Verificación |
| :--- | :--- |
| B1 | `contexts/*` no importa `domain` ni `application` de otro contexto. |
| B2 | `api/routers/*` no importa `contexts/*/infrastructure`; usa `api/composition.py`. |
| B3 | El SDK del LLM solo se importa en adaptadores de `infrastructure` de contextos con puerto `LLMProvider`. |
| B4 | `financia_mcp` no importa SQLAlchemy, drivers PostgreSQL ni `contexts/*/infrastructure`. |
| B5 | Endpoints OpenAPI y herramientas MCP coinciden con el código (método + ruta). |
| B6 | Tablas de negocio con `organizacion_id` y lecturas filtradas por organización o por FK de padre tenant. |

## 2. Cambios de código necesarios para dejar el repo en 0

- `src/financia/api/composition.py`: fábricas de repositorios y adaptadores
  para que ningún router importe infraestructura; `resumen_propuesta()`
  concentra la lectura filtrada por organización.
- `src/financia/api/routers/{donantes,convenios,gastos,asistente,informes,normativa,auditoria}.py`:
  usan las fábricas de composición.
- `src/financia/api/routers/salud.py` y `src/financia/api/app.py`:
  `GET /api/v1/salud` y `GET /api/v1/listo`, compatibles con el OpenAPI.
- `src/financia/api/routers/gastos.py` y
  `src/financia/api/schemas/gastos.py`:
  `POST /api/v1/gastos/{gastoId}/extraccion` (202, `ExtraccionAceptada`),
  reutilizando la extracción y propuesta existentes.
- `skills/arch-guard/{SKILL.md,scripts/arch_guard.py,REVISION.md}`.

No se modificaron `docs/specs/sdd/*.yaml`, `docs/specs/features/*.feature` ni
los contratos.

## 3. Verificación ejecutada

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

```bash
.venv/Scripts/python.exe -m ruff check src tests skills
# All checks passed!

$env:PYTHONPATH='src'; .venv/Scripts/python.exe -m pytest -q
# 113 passed, 1 skipped
```

Las mutaciones M1–M4 y M3-bis, con su salida real, están en
`skills/arch-guard/REVISION.md`. Cada una se ejecutó sobre una copia limpia con
`--root`; las cuatro regresiones exigidas devolvieron `exit 1` con la regla
esperada (B1, B5, B6 y B4).

## 4. Revisión humana

El informe de revisión humana de la primera versión de la Skill, con los
falsos positivos y las reglas demasiado laxas que se corrigieron, está en
`skills/arch-guard/REVISION.md` §2. Los defectos principales fueron: la ruta
de módulo de B5 sin `src/` (29 falsos positivos), B5 sin comparación de método
HTTP, B6 sin inspección efectiva de consultas encadenadas y B6 con falso
positivo en lecturas hijas.
