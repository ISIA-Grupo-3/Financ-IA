# NFR-02 — Latencia del asistente normativo (C12)

**Fecha:** 2026-12-07T18:38:02.536857+00:00  
**Muestra:** 20 consultas de referencia: 10 dentro del corpus, 4 fuera y 6 repeticiones de preguntas dentro. No se inventaron preguntas.

| Corrida | Muestras | Modelo | P50 total | P95 total | P99 total | P95 recuperación | P95 generación | Errores LLM | Degradados léxicos |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| real | 20 | `gemini-3.5-flash-lite` | 1369.24 | 3510.58 | 6520.83 | 1795.89 | 2037.05 | 0 | 20 |

## Evaluación

| Criterio | Resultado |
| :--- | :--- |
| real · `muestrasSuficientes` | PASS |
| real · `p95Cumple6000` | PASS |
| real · `p99Cumple10000` | PASS |
| real · `sinErroresLlm` | PASS |
| real · `primerTokenMedido` | NO CUMPLE / NO MEDIDO |

## Límite conocido

El primer token no se mide: el endpoint entrega la respuesta completa y luego emite las etapas SSE. Por tanto, NFR-02 no puede declararse cumplido en su totalidad con la implementación actual.
