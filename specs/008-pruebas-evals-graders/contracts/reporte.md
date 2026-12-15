# Contrato: Reporte de corrida de evals

**Spec**: [spec.md](../spec.md) · **Requisitos**: EV-10, EV-04, EV-01

Formato del reporte que produce cada corrida del pipeline. Archivos:
`evals/reports/corrida-<fecha>-<modo>.json` (datos) y
`corrida-<fecha>-<modo>.md` (resumen legible). Entidad: ReporteEvals en
[data-model.md](../data-model.md).

## Esquema JSON

```json
{
  "corrida_id": "2026-12-15-simulado",
  "fecha": "2026-12-15",
  "modo": "simulado",
  "rubrica_version": "1.0.0",
  "resumen": {
    "tareas_evaluadas": 22,
    "pass": 19,
    "fail": 2,
    "error": 1,
    "tasa_aprobacion": 0.864
  },
  "tasa_aprobacion": {
    "por_tarea": {"T-rf15-tope-admin-exacto": 1.0, "T-CTRL-02": 0.0},
    "por_grader": {"determinista": 0.909, "llm_judge": 0.909},
    "por_dimension": {
      "calidad_codigo": 0.86, "legibilidad": 0.95,
      "cobertura_casos_borde": 0.82, "pruebas_enganosas": 0.91
    }
  },
  "veredictos": [
    {
      "tarea_id": "T-CTRL-02",
      "grader": "llm_judge",
      "modo": "simulado",
      "resultado": "fail",
      "detalle": [],
      "calificaciones": [
        {"dimension": "pruebas_enganosas", "puntaje": 1,
         "justificacion": "Aserciones vacías: assert True en 3 de 4 pruebas."}
      ],
      "fecha": "2026-12-15"
    }
  ],
  "metricas_nfr": {
    "NFR-01": {"P95_ms": 210, "P99_ms": 640, "cumple": true},
    "NFR-02": {"P95_ms": 4300, "P99_ms": 8100, "cumple": true},
    "NFR-03": {"P95_ms": 9800, "P99_ms": 15500, "cumple": true},
    "NFR-04": {"tasa_5xx": 0.002, "cumple": true},
    "NFR-08": {"campos": 0.93, "nit_valor": 0.96, "cumple": true},
    "NFR-09": {"correctas_con_cita": 0.87, "sin_fundamento_fuera": 0.9, "cumple": true}
  },
  "cobertura": {
    "lineas_total": 0.83,
    "umbral": 0.80,
    "cumple": true,
    "por_paquete": {
      "gestion_fondos.domain": 0.88,
      "gestion_fondos.application": 0.84,
      "financia_mcp": 0.81
    }
  },
  "calibracion": {
    "referencia": "evals/calibracion/calibracion.md",
    "acuerdo_pass_fail": 0.9,
    "desacuerdo_maximo_aceptado": 0.2,
    "cumple": true
  }
}
```

## Reglas

| # | Regla |
| :--- | :--- |
| 1 | `resumen.pass + fail + error = tareas_evaluadas`; `error` nunca suma a Pass (EV-07). |
| 2 | `tasa_aprobacion` se calcula sobre tareas evaluadas, excluyendo las de control del denominador de la tasa del equipo (las de control se listan aparte). |
| 3 | `metricas_nfr` solo incluye NFR medidos en la corrida; un NFR sin medición se omite y el resumen Markdown lo declara "no medido" (nunca "cumple"). |
| 4 | `cobertura.cumple` es `lineas_total >= umbral` (0.80, EV-01). |
| 5 | El resumen Markdown incluye la tabla exigida por el curso: tasa de aprobación de artefactos, cumplimiento P95/P99 y calibración humano vs. juez. |
| 6 | En modo `simulado`, dos corridas sobre las mismas entradas producen veredictos, calificaciones y tasas idénticos; las salidas crudas adjuntas solo pueden diferir en los tiempos de ejecución impresos por las herramientas (verificable comparando el JSON sin el campo `salida`). |

## Evidencia asociada (E2-05)

Cada corrida copia su reporte a `evidence/e3/` con el comando exacto
ejecutado y la salida de consola, para que el informe técnico (sección 3 del
curso) pueda citar corridas reproducibles.
