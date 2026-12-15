# Evidencia — Entregable 3

Evidencia reproducible de las corridas del Entregable 3 (hereda la regla
E2-05 de la constitución: toda medición deja fecha, comando ejecutado y
salida; un NFR sin medición reproducible no se declara cumplido).

## Convención

Cada corrida de la suite, del pipeline de evals o de una medición NFR deja
aquí un archivo con:

1. **Fecha** de la corrida.
2. **Comando exacto** ejecutado (reproducible literalmente).
3. **Salida** relevante (resumida si es extensa).

## Contenido esperado (Spec 008)

| Archivo | Qué evidencia | Tarea |
| :--- | :--- | :--- |
| `cobertura-baseline.md` | Cobertura por paquete antes de ampliar la suite. | T004 |
| `bdd-sync-baseline.md` | Emparejamiento escenario↔prueba inicial. | T005 |
| `cobertura-final.md` | Cobertura ≥ 80 % por paquete tras US1. | T016 |
| `dataset-valido.md` | Salida del validador del Golden Dataset. | T023 |
| `corrida-control.md` | Juego de control del pipeline (T-CTRL-01/02). | T030 |
| `corrida-dataset.md` | Corrida completa del dataset (modo simulado). | T032 |
| `calibracion.md` | Matriz de acuerdo humano vs. juez. | T031 |

Los NFR medidos (NFR-01..04, NFR-08, NFR-09) se archivan aquí vía
`scripts/medir_nfr_e3.py` (EV-04).
