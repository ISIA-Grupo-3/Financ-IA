# Data Model — Spec 008: Pruebas de software y evals del proceso asistido por IA

**Fecha**: 2026-12-15 · **Spec**: [spec.md](spec.md)

Entidades del **proceso de evaluación**. Ninguna pertenece al modelo de
dominio del producto (`docs/specs/sdd/domain-model.yaml` no cambia); todas
viven como archivos versionados en `evals/`. Los tipos primitivos son
`string`, `int`, `float`, `bool`, `date`, `enum` y listas de estos.

## TareaDorado (Golden Task)

Unidad de evaluación del proceso de ingeniería asistida. Un archivo YAML por
tarea en `evals/golden/<categoría>/T-xx.yaml`.

| Campo | Tipo | Obligatorio | Reglas de validación |
| :--- | :--- | :--- | :--- |
| `id` | string | Sí | Patrón `T-[a-z0-9-]+`, único en el dataset. |
| `categoria` | enum | Sí | `regla_negocio` \| `defecto` \| `casos_borde` \| `refactor`. |
| `titulo` | string | Sí | ≤ 100 caracteres. |
| `enunciado` | string | Sí | Qué debe hacer la IA, en lenguaje de tarea de ingeniería. |
| `contexto` | object | Sí | Módulos/agregados afectados (`src/…`), requisitos RF/NFR e invariantes INV relacionadas (deben existir en `requirements.yaml`/`domain-model.yaml`). |
| `criterios` | list[CriterioAceptacion] | Sí | ≥ 1; cada uno verificable automáticamente (EV-06). |
| `entrada` | object | Sí | Artefactos de entrada: archivos base, parche o repositorio de referencia. |
| `esperado` | object | Sí | Descripción del artefacto correcto esperado (referencia para el juez). |
| `dificultad` | enum | No | `baja` \| `media` \| `alta` (por defecto `media`). |

**Relaciones**: 1..N con CriterioAceptacion. 1..N con VeredictoGrader por
corrida (un VeredictoGrader referencia la tarea evaluada).

## CriterioAceptacion

Enunciado exacto y verificable de una tarea dorada.

| Campo | Tipo | Obligatorio | Reglas |
| :--- | :--- | :--- | :--- |
| `id` | string | Sí | Único dentro de la tarea (C1, C2, …). |
| `enunciado` | string | Sí | Preciso y sin ambigüedad; el validador rechaza criterios sin verificador posible. |
| `verificacion` | enum | Sí | `pytest` \| `grader_determinista` \| `esquema` \| `contrato` \| `heuristica` \| `juez`. |
| `comando` | string | Sí | Comando ejecutable que lo verifica (exit 0 = cumple). |
| `bloqueante` | bool | No | Si es `true` (por defecto), su incumplimiento hace Fall la tarea. |

## Rubrica

Definición versionada de lo que juzga el LLM-as-a-Judge. Archivo:
`evals/graders/rubrica.yaml`.

| Campo | Tipo | Obligatorio | Reglas |
| :--- | :--- | :--- | :--- |
| `version` | string | Sí | Semántica; cambia con cada ajuste de umbral (la calibración cita la versión). |
| `escala` | enum | Sí | `1-5` \| `pass_fail`. Elegida: `1-5` con corte Pass ≥ 4. |
| `dimensiones` | list[Dimension] | Sí | Exactamente las 4 exigidas: `calidad_codigo`, `legibilidad`, `cobertura_casos_borde`, `pruebas_enganosas` (detección). |
| `politica_decision` | object | Sí | Determinista: Pass si toda dimensión ≥ 4 y ninguna `pruebas_enganosas` detectada; empates resueltos por la política escrita. |
| `desacuerdo_maximo_aceptado` | float | Sí | Acuerdo mínimo humano vs. juez sobre la muestra de calibración (EV-09). |
| `instrucciones_juez` | string | Sí | Prompt base con la rúbrica; idéntico en modo real y simulado. |

**Dimension**: `nombre`, `definicion`, `nivel_1`..`nivel_5` (anclas de la
escala, en español), `peso`.

## VeredictoGrader

Resultado de un grader sobre un artefacto candidato de una tarea.

| Campo | Tipo | Obligatorio | Reglas |
| :--- | :--- | :--- | :--- |
| `tarea_id` | string | Sí | Referencia una TareaDorado. |
| `grader` | enum | Sí | `determinista` \| `llm_judge`. |
| `modo` | enum | Sí | `real` \| `simulado`. |
| `resultado` | enum | Sí | `pass` \| `fail` \| `error` (`error` = no pudo verificarse; nunca cuenta como pass, EV-07). |
| `detalle` | list[Verificacion] | Sí | Una por verificación del grader con su salida. |
| `calificaciones` | list[Calificacion] | No | Solo el juez: dimensión, puntaje 1-5, justificación textual. |
| `fecha` | date | Sí | Fecha de la corrida. |

**Verificacion**: `nombre`, `resultado` (`pass`/`fail`/`error`), `salida`
(string, truncada), `duracion_ms` (int). **Calificacion**: `dimension`,
`puntaje` (1-5), `justificacion`.

## ReporteEvals

Consolidado versionado de una corrida del pipeline. Archivo:
`evals/reports/corrida-<fecha>-<modo>.json` + resumen `.md`.

| Campo | Tipo | Obligatorio | Reglas |
| :--- | :--- | :--- | :--- |
| `corrida_id` | string | Sí | `<fecha>-<modo>`; reproducible en modo simulado. |
| `modo` | enum | Sí | `real` \| `simulado`. |
| `veredictos` | list[VeredictoGrader] | Sí | Todos los emitidos en la corrida. |
| `tasa_aprobacion` | object | Sí | Por tarea, por grader y por dimensión de la rúbrica (EV-10). |
| `metricas_nfr` | object | Sí | P95/P99 de NFR-01..04 y resultados NFR-08/09 de la corrida (EV-04, EV-10). |
| `calibracion` | object | No | Referida cuando la corrida incluye calibración (EV-09). |
| `cobertura` | object | Sí | Cobertura de líneas por paquete domain/application/MCP (EV-01). |

## CalibracionJuez

Matriz de acuerdo entre revisión humana y juez sobre una muestra.

| Campo | Tipo | Obligatorio | Reglas |
| :--- | :--- | :--- | :--- |
| `rubrica_version` | string | Sí | Versión de la rúbrica calibrada. |
| `muestra` | list[FilaMuestra] | Sí | ≥ 10 filas: artefacto, veredicto humano, veredicto juez, calificaciones por dimensión. |
| `participantes` | list[string] | Sí | Revisores humanos del equipo. |
| `fecha` | date | Sí | — |
| `acuerdo` | object | Sí | Coincidencia Pass/Fail y por dimensión; se compara con `desacuerdo_maximo_aceptado` de la rúbrica. |

**FilaMuestra**: `artefacto`, `tarea_id`, `humano_pass` (bool),
`juez_pass` (bool), `humano` (map dimensión→1-5), `juez` (map dimensión→1-5).

## Diagrama de relaciones

```text
TareaDorado 1──N CriterioAceptacion
TareaDorado 1──N VeredictoGrader (por corrida)
Rubrica 1──N Calificacion (dimensiones del juez)
Rubrica 1──1 CalibracionJuez (versión calibrada)
ReporteEvals 1──N VeredictoGrader
ReporteEvals 1──1 CalibracionJuez (opcional)
```

## Reglas globales de validación (validador_dataset.py, EV-06)

1. Todo `id` de tarea único y bien formado.
2. Todo `contexto.requisitos`/`invariantes` existe en `requirements.yaml` /
   `domain-model.yaml` (trazabilidad real, no declarativa).
3. Todo criterio declara `verificacion` y `comando` ejecutable.
4. Las 4 categorías del curso tienen ≥ 1 tarea; total ≥ 20.
5. Las 2 tareas de control (T-CTRL-01 Pass, T-CTRL-02 Fail) existen.
6. Fallo de validación = error con archivo, campo y razón (exit 2).
