# Evidencia E2 — Misión C2: plan técnico y contratos del prototipo

**Fecha**: 2026-12-06
**Rama**: `entregable-2`
**Modelo**: DeepSeek V4.1 Flash 1017
**Alcance**: diseño técnico de `specs/007-prototipo-financia` con spec-kit
(`plan`, `tasks`, `analyze`), contratos y `docs/e2/DECISIONES.md`. No se
implementó código de producto.

## 1. Qué se generó

| Artefacto | Contenido |
| :--- | :--- |
| `specs/007-prototipo-financia/plan.md` | Technical Context completo, Constitution Check de 11 gates (6 principios + E2-01..E2-05), AD-01..AD-06, estructura real del repo, trazabilidad RF/NFR. |
| `specs/007-prototipo-financia/research.md` | Decisiones R-01..R-19, alternativas y resolución de incógnitas. |
| `specs/007-prototipo-financia/data-model.md` | Tablas, columnas, tipos, PK/FK, índices, `CHECK`, triggers, diagrama ER Mermaid y campos restringidos canónicos. |
| `specs/007-prototipo-financia/contracts/openapi.yaml` | OpenAPI 3.1 con 19 rutas, 32 esquemas, `x-permisos` por operación y Problem Details. |
| `specs/007-prototipo-financia/contracts/mcp-tools.md` | Exactamente 5 herramientas MCP con entrada, salida, errores y permisos. |
| `specs/007-prototipo-financia/contracts/eventos.md` | `GastoConfirmado` y `PropuestaEmitida` con sobre, payload, outbox e idempotencia. |
| `specs/007-prototipo-financia/quickstart.md` | Recorrido de demostración de 10 pasos. |
| `specs/007-prototipo-financia/tasks.md` | 146 tareas por historia, con pruebas y citas a campos restringidos. |
| `docs/e2/DECISIONES.md` | AD-01..AD-06 en formato Contexto / Alternativas / Decisión / Consecuencias / NFR, más tabla comparativa. |

## 2. Qué se revisó y resultado

- [x] `plan.md` sin incógnitas pendientes y con Technical Context completo.
- [x] Constitution Check con los seis principios y las cinco reglas E2.
- [x] AD-01..AD-06 con alternativas, decisión, consecuencias y NFR.
- [x] `data-model.md` con tablas, tipos, claves, índices, restricciones y ER
  Mermaid.
- [x] `contracts/openapi.yaml` válido con `yaml.safe_load`.
- [x] `contracts/mcp-tools.md` con exactamente 5 herramientas.
- [x] `contracts/eventos.md` con `GastoConfirmado` y `PropuestaEmitida`.
- [x] `quickstart.md` con 10 pasos.
- [x] Tabla de trazabilidad 15/15 RF y 11/11 NFR.
- [x] `tasks.md` con 146 tareas en formato checklist y 28/28 campos
  restringidos citados.
- [x] `docs/specs/sdd/*.yaml` y `docs/specs/features/*.feature` sin cambios.
- [x] Sin secretos (`AIza`, `sk-`, claves privadas, tokens Slack) ni `.env`.

**Revisión humana**: el contenido fue generado por IA y queda sujeto a la
aprobación del responsable de calidad del Grupo 3 antes del merge. El commit
registra el tráiler `AI-Session` y esta evidencia es el anexo verificable.

## 3. Verificación real (comandos y salida)

### 3.1 Auditoría determinista `rtm-audit`

```text
$ .venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py

Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
```

### 3.2 Validación de `contracts/openapi.yaml` con `yaml.safe_load`

```text
$ .venv\Scripts\python.exe -c "import yaml; d=yaml.safe_load(open('specs/007-prototipo-financia/contracts/openapi.yaml', encoding='utf-8')); print('OpenAPI:', d['openapi']); print('Paths:', len(d['paths'])); print('Schemas:', len(d['components']['schemas'])); print('yaml.safe_load: OK')"

OpenAPI: 3.1.0
Paths: 19
Schemas: 32
yaml.safe_load: OK
```

### 3.3 Trazabilidad RF-01..RF-15 en `plan.md`

```text
RF-01: 1
RF-02: 1
RF-03: 1
RF-04: 1
RF-05: 1
RF-06: 1
RF-07: 1
RF-08: 1
RF-09: 1
RF-10: 1
RF-11: 1
RF-12: 1
RF-13: 1
RF-14: 1
RF-15: 1
TOTAL RF con al menos una fila: 15 / 15
```

### 3.4 Formato de tareas y citas de campos restringidos

```text
TASKS total: 146
TASKS bad format: 0
CONSTRAINED fields: 28
CONSTRAINED missing citations: 0
```

### 3.5 Herramientas MCP

```text
MCP tools: ['registrar_gasto', 'consultar_saldo_rubro', 'listar_gastos', 'generar_informe', 'buscar_normativa']
MCP count: 5
MCP exactly 5: True
```

### 3.6 Sin cambios en la fuente de verdad y sin secretos

```text
$ git diff --name-only -- docs/specs/sdd docs/specs/features
( vacío, exit 0 )

SECRETS scan files: 11
SECRETS findings: none

.env NOT PRESENT
```

## 4. Informe de `/speckit.analyze` (corregido)

| ID | Categoría | Severidad | Ubicación | Hallazgo | Corrección | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| A1 | Inconsistencia | HIGH | `spec.md` US7; `mcp-tools.md` §1.1 | El escenario US7.2 habla de "una herramienta MCP que confirma", pero las 5 herramientas fijas no incluyen `confirmar_gasto`. | `registrar_gasto` con `confirmar=true` exige scope humano `gastos:write`; el agente solo tiene `gastos:propose` y recibe 403. Se mantienen exactamente 5 herramientas. | Resuelto en contrato; requiere validación humana de la interpretación. |
| A2 | Ambigüedad | MEDIUM | `spec.md` NFR-06; `research.md` | "Aviso ≤ 1.000 ms" con extracción asíncrona no estaba definido. | R-19: el POST responde ≤ 1 s con `estadoExtraccion`; la UI consulta cada 1 s y muestra `NoDisponible`. | Resuelto. |
| A3 | Falta de especificación | MEDIUM | `spec.md` RF-11 | No se define si el corte filtra por fecha del Soporte o por fecha de Confirmación. | R-18: se filtra por `fecha_soporte <= fecha_corte`; los saldos se calculan a la fecha de corte. | Resuelto. |
| A4 | Inconsistencia | LOW | `plan.md` árbol; `tasks.md` convenciones | Faltaban `cli.py`, `.importlinter` y `scripts/dev/verificar.ps1`; `web/tests` vs `web/src/tests`. | Se agregaron al árbol y se alineó la convención. | Resuelto. |
| A5 | Cobertura | LOW | `tasks.md` | Citas de campos agrupadas tras un solo `data-model.md:`; el chequeo exige cita por campo. | Se expandió a una cita `data-model.md: <tabla>.<columna>` por campo. | Resuelto. |
| A6 | Inconsistencia | LOW | `openapi.yaml` `InformeEjecucion.saldos` | Reutilizaba `SaldoRubro` con `ejecutado`/`version` actuales, no históricos. | Se creó `SaldoInforme` con `ejecutadoHastaCorte`. | Resuelto. |
| A7 | Cobertura | LOW | `data-model.md` `lineas_informe` | No guardaba snapshot del Soporte para el PDF. | Se agregaron `soporte_nombre_archivo` y `soporte_hash_sha256`. | Resuelto. |
| A8 | Cobertura | MEDIUM | `tasks.md` NFR-02/04/08/09 | Algunas tareas no explicitaban el umbral numérico. | Se añadieron los umbrales del E1 a T048, T069, T090 y T091. | Resuelto. |
| A9 | Constitución E2-05 | MEDIUM | NFR-06/NFR-10 | La medición estaba solo en `tests/`, no en un script de `scripts/`. | Se agregaron `scripts/resilience/nfr06_llm.py` y `scripts/security/nfr10_aislamiento.py`. | Resuelto. |
| A10 | Orden de tareas | LOW | `tasks.md` T014/T017/T018/T019/T024 | RLS y tablas técnicas se creaban antes de la migración inicial. | T014 define políticas para que T024 las aplique; T017/T018/T019 remiten sus tablas a T024. | Resuelto. |
| A11 | Inconsistencia | LOW | `plan.md`, `research.md`, `tasks.md` | Respaldo NFR-07 en `.ps1` con despliegue Linux. | Se cambió a `nfr07_restauracion.py`. | Resuelto. |
| A12 | Constitución E2-02 | LOW | `openapi.yaml` | Los permisos no estaban declarados por operación. | Se agregó `x-permisos` a 21 operaciones y los scopes `fondos:write`, `informes:read`, `auditoria:read`. | Resuelto. |
| A13 | Terminología | LOW | `plan.md`, `tasks.md` | Rutas con `{id}` vs `{gastoId}`/`{convenioId}`. | Se alinearon los nombres de parámetros con OpenAPI. | Resuelto. |
| A14 | Inconsistencia | LOW | `plan.md` dependencias | Faltaban React Router, TanStack Query y `schemathesis`. | Se agregaron a Technical Context. | Resuelto. |
| A15 | Terminología | LOW | `data-model.md` | Tablas técnicas podían confundirse con agregados. | Se agregó la nota de entidades y la consistencia de tenant en tablas hijas. | Resuelto. |

**Métricas**: 26 requisitos (15 RF + 11 NFR), 146 tareas, cobertura 100 %,
0 duplicaciones, 0 issues CRITICAL, 1 interpretación HIGH (A1) documentada y
sujeta a validación humana.

## 5. Riesgos y supuestos abiertos

1. **A1 (MCP y confirmación)**: se resolvió sin una sexta herramienta. Si el
   equipo prefiere una herramienta `confirmar_gasto`, hay que cambiar el
   contrato y la especificación de RF-12; no se hizo para no inventar una sexta
   herramienta.
2. **Gemini 2.5 Flash** sigue siendo una dependencia externa; NFR-06 se mitiga
   con reintentos, circuit breaker y registro manual. La medición real queda en
   las tareas de Polish.
3. **RAG**: el umbral estricto > 0,75 se fijó según INV-NOR-01; el borde exacto
   0,75 no fundamenta. La calidad NFR-09 se medirá con el corpus real.
4. **Informe**: el corte por `fecha_soporte` es una decisión de realización
   documentada en R-18; si el negocio prefiere `confirmado_at`, se cambia antes
   de implementar.
5. **CondicionElegibilidad**: el objeto de valor del `Convenio` no se
   materializa porque ningún RF lo ejercita; se deja documentado en
   `data-model.md` para no crear una regla nueva.
