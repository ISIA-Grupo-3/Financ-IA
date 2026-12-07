# NFR-02 — Latencia del asistente normativo (C12)

**Fecha:** 2026-12-07T18:38:30.919262+00:00  
**Muestra:** 20 consultas de referencia: 10 dentro del corpus, 4 fuera y 6 repeticiones de preguntas dentro. No se inventaron preguntas.

| Corrida | Muestras | Modelo | P50 total | P95 total | P99 total | P95 recuperación | P95 generación | Errores LLM | Degradados léxicos |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| simulado | 20 | `simulado-extractivo` | 14.02 | 20.27 | 101.08 | 8.22 | 0.01 | 0 | 20 |

## Evaluación

| Criterio | Resultado |
| :--- | :--- |
| simulado · `muestrasSuficientes` | PASS |
| simulado · `p95Cumple6000` | PASS |
| simulado · `p99Cumple10000` | PASS |
| simulado · `sinErroresLlm` | PASS |
| simulado · `primerTokenMedido` | NO CUMPLE / NO MEDIDO |

## Límite conocido

El primer token no se mide: el endpoint entrega la respuesta completa y luego emite las etapas SSE. Por tanto, NFR-02 no puede declararse cumplido en su totalidad con la implementación actual.
