# Implementation Plan: Seguridad del código generado por IA y análisis de vulnerabilidades (Entregable 3, punto 3)

**Branch**: `009-seguridad-codigo-ia` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/009-seguridad-codigo-ia/spec.md`

## Summary

Endurecer el prototipo del Entregable 2 frente a ataques reales con tres piezas:
(1) un modelado de amenazas STRIDE/OWASP versionado (`threat-model.md`) con 4
vectores críticos reales para esta arquitectura y una matriz de exposición por
endpoint/contexto; (2) una batería de ≥ 15 pruebas negativas de penetración
automatizadas en `tests/security/` con marcador propio `seg("SEG-xx")`, que
documentan el comportamiento ANTES (ataque triunfa contra el código sin
endurecer o contra un control deliberadamente relajado en fixture) y DESPUÉS
(bloqueado), con evidencia reproducible en `evidence/e3/`; (3) endurecimiento
real en `src/` de las vulneraciones encontradas (membresía usuario↔organización
y rol contra el registro sembrado), auditoría de dependencias anti-alucinación
+ CVEs integrada al grader determinista del spec 008 como una verificación más
del repo, y registro de los defectos de seguridad de la IA en la bitácora
(PL-16).

## Technical Context

**Language/Version**: Python 3.12 (imagen Docker `python:3.12-slim`); host con
Python 3.13/3.14 vía `uv`. Pruebas con pytest 8 + pytest-asyncio + httpx
(ASGITransport), contra el PostgreSQL 16 publicado por `docker compose up -d db`.

**Primary Dependencies**: existentes: FastAPI, SQLAlchemy 2 (async), pytest,
pytest-cov, mypy, ruff (PATH del flake), PyYAML. Nueva de dev: `pip-audit`
(auditoría de CVEs con red; fallback a snapshot versionado sin red). Sin
dependencias alucinadas: toda nueva dependencia MUST existir en PyPI y quedar
fijada en `requirements-dev.txt`.

**Storage**: sistema de archivos: modelado en `specs/009-seguridad-codigo-ia/`,
pruebas en `tests/security/`, snapshot de CVEs en
`evals/seguridad/snapshot-dependencias.json`, evidencia en `evidence/e3/`. Sin
base de datos nueva.

**Testing**: la suite de seguridad corre dentro de la suite completa (`pytest`)
y aislada con un solo comando (`pytest tests/security -m seg`). Los vectores
mitigados por diseño usan dobles vulnerables en fixture (control relajado,
declarado como tal); los hallazgos reales se demuestran primero en rojo contra
el código sin endurecer (corrida "antes") y en verde tras el fix ("después").

**Target Platform**: Linux (Docker Compose para `db`) y host con `uv`.
**Project Type**: capa de seguridad de proceso sobre un monolito modular
web-service existente (FastAPI + React + MCP).
**Performance Goals**: suite de seguridad ≤ 60 s; auditoría de dependencias
≤ 30 s con snapshot.
**Constraints**: un solo comando por verificación (SEG-11); operación sin
`GEMINI_API_KEY`; ningún verificador reporta Pass por omisión; commit solo con
`rtm-audit --write` 0 errores y `arch-guard` 0 violaciones; mypy en 0 errores
(159 archivos) — no se rompe.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principio / regla | Veredicto | Justificación |
| :--- | :--- | :--- |
| I. Especificación como fuente de verdad | ✅ | Los `SEG-xx` son requisitos de proceso; `docs/specs/sdd/*` y la RTM no se modifican. |
| II. DDD estricto | ✅ | No se tocan agregados ni glosario. El endurecimiento usa el agregado `Usuario` existente (membresía y rol ya son atributos suyos). |
| III. Confirmación humana obligatoria | ✅ | El vector V1 ataca precisamente esta regla; el endurecimiento refuerza que el agente nunca confirma y que `gastos:write` exige humano registrado. |
| IV. Sobre-ejecución bloqueante | ✅ | No se toca la lógica de negocio de saldos. |
| V. Verificación determinista externa | ✅ | Las pruebas negativas las genera un agente IA distinto del que escribió el código; el grader determinista las ejecuta; commit solo con 0 errores de `rtm-audit`. |
| VI. Simplicidad y trazabilidad | ✅ | Cada prueba de seguridad declara `seg("SEG-xx")`; la evidencia antes/después lleva fecha, comando y salida (E2-05). |
| E2-04. Pruebas trazables | ✅ | SEG-05 extiende la regla a `tests/security/` con el marcador `seg()`; `bdd-pytest-sync` se extiende (no se duplica) para reconocerlo. |
| E2-05. Medición reproducible | ✅ | SEG-06/SEG-10: evidencia con fecha, comando y salida; dependencias con snapshot y fecha de corte; "no medido" declarado donde aplique. |

**Violaciones**: ninguna. No hay entradas en Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/009-seguridad-codigo-ia/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── threat-model.md       # Phase 1 output: STRIDE/OWASP + matriz (SEG-01, SEG-02)
├── quickstart.md         # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   ├── marcador-seg.md  # Contrato del marcador seg() y la trazabilidad SEG-xx
│   ├── auditoria-dependencias.md  # Contrato del script y su snapshot
│   └── evidencia-antes-despues.md  # Contrato de la evidencia del punto 3
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
tests/security/                     # NUEVO — SEG-04: batería de pruebas negativas
├── conftest.py                     # Fixtures: org/usuario sembrados, control relajado
├── test_seg_v1_control_acceso.py   # Cross-tenant, escalamiento de rol, agente→humano
├── test_seg_v2_inyeccion.py        # SQLi, prompt injection (directa/indirecta), log injection
├── test_seg_v3_secretos.py         # Secret-scanning, logs, eco de errores, .env
├── test_seg_v4_dependencias.py     # Anti-alucinación y CVEs (invoca el script)
└── test_seg_v5_parametros.py       # Manipulación de parámetros de API

scripts/auditar_dependencias.py     # NUEVO — SEG-10: anti-alucinación + CVEs (snapshot/pip-audit)

evals/seguridad/
└── snapshot-dependencias.json      # CVEs conocidos con fecha de corte (fallback offline)

src/financia/api/deps.py            # ENDURECIDO — SEG-08: membresía + rol contra UsuarioModel
skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py  # EXTENDIDO — SEG-05: marcador seg()
evals/graders/grader_determinista.py  # INTEGRADO — SEG-11: verificación audit_dependencias
evidence/e3/                        # Evidencia antes/después + auditoría (SEG-06, SEG-10)
docs/specs/prompt-logbook-2.md      # PL-16 (SEG-09)
README.md                           # §14 nueva (SEG-04..SEG-12: cómo ejecutar y verificar)
```

## Phase 0: Research

Ver `research.md`. Hallazgos clave de la auditoría de código previa:

- **V1 (real)**: `deps.py::obtener_actor` acepta `X-Organizacion-Id` y `X-User-Id`
  como cabeceras independientes: no valida que el usuario pertenezca a la
  organización ni que el rol declarado (`X-Rol`) coincida con el registrado. El
  agregado `Usuario` ya tiene `organizacion_id` y `rol` — el control puede
  validarse contra `identidad.usuarios`.
- **V2 (diseño)**: toda consulta pasa por SQLAlchemy ORM parametrizado; los
  `text()` son `server_default` constantes. La `pregunta` del RAG fluye al
  prompt del LLM (modo real) y al `puntaje_lexico` (simulado): la inyección de
  prompt es la variante real a atacar. `_id_seguro` sanea `X-Request-ID` /
  `X-Trace-ID` en el middleware.
- **V3 (parcial)**: el token usa `SecretStr` + `compare_digest`; el log JSON
  solo registra metadatos y el middleware evita registrar el mensaje de errores
  de commit. Falta un barrido de secretos versionado y pruebas de no-eco.
- **V4 (no medido)**: no existe auditoría de dependencias; `requirements.txt`
  usa rangos y no hay verificación anti-alucinación ni de CVEs.

## Phase 1: Design

### 1.1 Endurecimiento (SEG-08) — `obtener_actor`

1. **Membresía**: tras resolver `organizacion_id` y `usuario_id`, consultar
   `identidad.usuarios` por `(id, organizacion_id)`; si el usuario no existe,
   no pertenece a la organización o está inactivo → `NoAutenticadoError` (401,
   sin revelar cuál condición falló). El agente MCP (token de servicio) queda
   exento de membresía — es un actor de servicio que actúa en nombre de un
   usuario sembrado: se valida que ese usuario exista y esté activo en la
   organización.
2. **Rol**: el rol efectivo es el del registro (`Usuario.rol`); la cabecera
   `X-Rol` solo se acepta si coincide con el rol registrado, si no → 401. Esto
   cierra el escalamiento `X-Rol: admin` de un usuario no-admin.
3. La consulta de membresía usa la sesión del request si ya existe, o una
   corta contra el `sessionmaker` de la app; es de solo lectura.
4. **Compatibilidad**: el seed siembra la Tesorera Demo en la organización
   sembrada con rol `tesorero` — la demo del README sigue operativa sin
   cambios. Los tests de integración existentes usan organizaciones y usuarios
   aleatorios creados por ellos mismos: se ajustarán los helpers para sembrar
   el usuario de la org de prueba donde hagan falta (ver tasks).

### 1.2 Batería de pruebas (SEG-04..SEG-07) — `tests/security/`

20 pruebas negativas en 5 módulos (18 del inventario de `research.md` §3,
más la prueba de regresión SEG-12 y la separación de parámetros):

| Módulo | Vector | Pruebas | Modo antes/después |
| :--- | :--- | :--- | :--- |
| `test_seg_v1_control_acceso.py` | V1 | 9: lectura cross-tenant (convenio, gasto, auditoría), confirmación cross-tenant, escalamiento `X-Rol: admin`, usuario de otra org, agente con `X-Actor-Tipo: Humano`, agente con scope `gastos:write`, MCP `confirmar=true` y regresión del control (SEG-12) | Real: rojo antes del fix, verde después |
| `test_seg_v2_inyeccion.py` | V2 | 4: SQLi en path/query params (ORM parametrizado), prompt injection directa, prompt injection indirecta vía fragmento malicioso, log injection en `X-Request-ID`/`Idempotency-Key` | Diseño: control relajado en fixture (doble vulnerable) + bloqueo verificado en el sistema real |
| `test_seg_v3_secretos.py` | V3 | 3: secret-scanning del árbol versionado, logs sin token ni datos personales, errores 401/403 sin eco + `.env` ignorado y `.env.example` sin secretos | Diseño/parcial: control relajado donde aplique |
| `test_seg_v4_dependencias.py` | V4 | 2: requirements resuelven a paquetes reales (anti-alucinación), sin CVEs conocidos según snapshot | Invoca `scripts/auditar_dependencias.py` |
| `test_seg_v5_parametros.py` | V2/extra | 2: `pageSize` desbordado y parámetros numéricos/fechas manipulados (`valor` negativo, `fechaSoporte` fuera de vigencia) | Real: errores controlados 4xx sin fuga |

**Trazabilidad**: cada prueba declara `@pytest.mark.seg("SEG-xx")` (y el vector
en el nombre/docstring). `bdd-pytest-sync` se extiende para: (a) aceptar el
marcador `seg` en decoradores y docstrings con ids `SEG-\d{2}`, (b) cargar los
ids válidos desde `specs/009-seguridad-codigo-ia/spec.md` y tratarlos como
trazabilidad válida (no huérfana). `--strict` y el emparejamiento Must no
cambian.

**Corrida antes/después (SEG-06)**: script único
`scripts/corrida_seguridad.py` no — se usa pytest directamente con dos
invocaciones documentadas: (a) ANTES: `git stash` del endurecimiento no es
reproducible; en su lugar, la corrida "antes" se captura en el orden natural de
implementación: las pruebas V1 se escriben primero, se ejecutan contra el código
sin endurecer (rojo = ataque triunfa) y la salida se guarda en
`evidence/e3/seguridad-antes.md`; luego se aplica el fix y la corrida completa
en verde se guarda en `evidence/e3/seguridad-despues.md`. Los vectores de diseño
(V2-V3) llevan su "antes" incorporado en el propio test (doble vulnerable en
fixture) y se documentan en la evidencia.

### 1.3 Auditoría de dependencias (SEG-10) — `scripts/auditar_dependencias.py`

1. **Anti-alucinación**: cada línea de `requirements.txt` /
   `requirements-dev.txt` debe resolver a una distribución instalada en el venv
   (`importlib.metadata`): un paquete declarado que no existe en el entorno
   (ni en PyPI) es el defecto "dependencia alucinada" → Fail.
2. **CVEs**: si `pip-audit` está instalado y hay red, corre contra los
   requirements y reporta; si no, compara las versiones instaladas contra el
   snapshot versionado `evals/seguridad/snapshot-dependencias.json` (fecha de
   corte declarada). Sin snapshot y sin red → "no medido" con su razón, exit 1.
3. Salida JSON + Markdown; exit 0 solo con 0 hallazgos; nunca Pass por omisión.

### 1.4 Integración al grader (SEG-11) — `grader_determinista.py`

Nueva verificación de repo `audit_dependencias` que invoca
`scripts/auditar_dependencias.py`. La suite de seguridad ya corre dentro de la
verificación `pruebas_pytest_cobertura_80` existente (misma suite, sin
duplicar). Un regreso de seguridad (prueba negativa roja, control retirado,
CVE) hace Fail el veredicto del repo → bloquea integración (SEG-12, EV-12).

### 1.5 Documentación (SEG-09, README)

- `threat-model.md`: STRIDE por endpoint + OWASP Top 10 + matriz de exposición
  (SEG-01, SEG-02) con los 4 vectores aprobados.
- PL-16 en `docs/specs/prompt-logbook-2.md`: defectos de seguridad que generó
  la IA (cabeceras sin validación de membresía/rol en `deps.py` — generado en
  el Entregable 2 — y cómo se corrigieron).
- README §14 nueva: cómo ejecutar la suite de seguridad, la corrida
  antes/después, la auditoría de dependencias y el modelado.
- `evidence/e3/README.md`: tabla de la evidencia nueva del punto 3.

## Complexity Tracking

| Item | Status |
| :--- | :--- |
| Validar membresía sin romper 169 pruebas existentes ni la demo | Resuelto en diseño §1.1.4: los helpers de integración siembran sus propios usuarios; el seed cubre la demo. |
| Corrida "antes" reproducible con un solo comando | Resuelto en §1.2: las pruebas V1 se escriben primero; el rojo contra el código sin endurecer ES la evidencia antes; no se usa `git stash`. |
| `bdd-pytest-sync` extendido sin duplicarlo | Resuelto en §1.2: misma Skill, marcador `seg` añadido; `verificar_trazabilidad_pruebas.py` hereda sin cambios. |
| pip-audit sin red (NixOS/entornos cerrados) | Resuelto en §1.3: snapshot versionado con fecha de corte; "no medido" declarado si no hay ninguna vía. |

## Tasks - NOT created yet

`tasks.md` se genera con `/speckit.tasks` (Phase 2). Los gates de commit:
`rtm-audit --write` 0 errores + `arch-guard` 0 violaciones + suite completa en
verde + mypy 0 errores + ruff limpio + `bdd-pytest-sync --strict` con `seg()`.
