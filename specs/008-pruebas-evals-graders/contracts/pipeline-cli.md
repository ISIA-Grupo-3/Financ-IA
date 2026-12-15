# Contrato: CLI del pipeline de evals

**Spec**: [spec.md](../spec.md) · **Requisitos**: EV-07, EV-08, EV-10, EV-11, EV-12

Interfaz de línea de comandos del pipeline. Es el "un solo comando" exigido por
EV-11 y el mecanismo de bloqueo de integración de EV-12.

## Sintaxis

```bash
python evals/run_pipeline.py [--tarea T-xx | --dataset] [--juez real|simulado|auto]
```

## Argumentos

| Argumento | Obligatorio | Default | Semántica |
| :--- | :--- | :--- | :--- |
| `--tarea T-xx` | No (mutuamente excluyente con `--dataset`) | — | Evalúa solo la tarea indicada. |
| `--dataset` | No | Sí (si falta `--tarea`) | Evalúa las tareas del dataset con artefacto candidato presente. |
| `--juez real` | No | `auto` | Fuerza juez real (requiere `GEMINI_API_KEY`; error si falta). |
| `--juez simulado` | No | `auto` | Fuerza juez simulado determinista. |
| `--juez auto` | No | `auto` | Real si `GEMINI_API_KEY` está definida y no vacía; simulado en caso contrario. |
| `--juego-control` | No | No | Evalúa solo las tareas de control `T-CTRL-01` (esperado Pass) y `T-CTRL-02` (esperado Fail). |
| `--solo-determinista` | No | No | Omite el LLM-as-a-Judge (para iteración rápida). |
| `--salida DIR` | No | `evals/reports/` | Directorio de reportes. |

## Códigos de salida (contractuales)

| Código | Significado | Efecto en integración (EV-12) |
| :--- | :--- | :--- |
| `0` | Todas las tareas del equipo evaluadas terminaron Pass en ambos graders. Las tareas de control `T-CTRL-*` se reportan pero no definen el exit (su validación es `--juego-control`; `T-CTRL-02` falla por diseño). | Integración permitida. |
| `1` | Al menos un veredicto Fail en una tarea del equipo. | Integración bloqueada hasta corrección o excepción documentada por el revisor humano. |
| `2` | Error de ejecución: un grader no pudo correr, dataset inválido o tarea inexistente. Nunca es Pass por omisión (EV-07). | Integración bloqueada. |

## Entradas

1. Tareas doradas: `evals/golden/**/*.yaml` validadas contra el esquema
   ([tarea-dorada.md](tarea-dorada.md)).
2. Artefactos candidatos: parche o archivos producidos por la IA, referenciados
   por la tarea (`entrada.artefacto_candidato`).
3. Rúbrica: `evals/graders/rubrica.yaml` ([rubrica.md](rubrica.md)).
4. Repositorio de trabajo (el grader determinista opera sobre el árbol actual).

## Salidas

1. Reporte de corrida JSON + resumen Markdown en `--salida`
   ([reporte.md](reporte.md)).
2. Evidencia de la corrida en `evidence/e3/` (fecha, comando, salida).
3. stdout: resumen por tarea (`T-xx: PASS/FAIL/ERROR (determinista|juez)`).

## Garantías

- Idempotente en modo `simulado`: misma entrada → mismo reporte (mismo hash).
- El juez nunca modifica archivos: solo lee artefactos y escribe reportes.
- Toda verificación del grader determinista adjunta su salida cruda (truncada a
  4.000 caracteres por verificación) en el reporte.
- Sin red en modo `simulado` (exigible con `HTTP_PROXY=` inválido).
