# Prueba de carga NFR-01 / NFR-04 (C12)

**Fecha:** 2026-12-07T18:55:56.826423+00:00  
**Base URL:** `http://127.0.0.1:8000`  
**Comando base:** `scripts/load_test.py --rps 20.0 --duration 600.0`

## Configuración

| Parámetro | Valor |
| :--- | :--- |
| RPS objetivo | 20.0 |
| Duración objetivo | 600.0 s |
| Peticiones programadas | 12000 |
| Mezcla | 99 % lectura / 1 % confirmación |
| Máx. en vuelo | 200 |
| Dataset | 50 ESAL, 100 Convenios, 500 Gastos |

## Resultado global

| Métrica | Resultado |
| :--- | ---: |
| Completadas | 12000 |
| Exitosas 2xx | 12000 |
| Errores 4xx | 0 |
| Errores 5xx | 0 |
| Errores de transporte | 0 |
| Tasa 5xx | 0.000 % |
| Duración real | 600.01 s |
| RPS alcanzado | 20.00 |
| P50 | 15.43 ms |
| P95 | 32.38 ms |
| P99 | 79.61 ms |
| Máximo | 156.42 ms |
| Objetivo sostenido | sí |

## Percentiles por endpoint

| Endpoint | n | 2xx | 4xx | 5xx | P50 ms | P95 ms | P99 ms | Máx. ms |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `CONFIRMACION /api/v1/gastos/{gastoId}/confirmacion` | 120 | 120 | 0 | 0 | 87.36 | 101.92 | 107.35 | 108.18 |
| `LECTURA /api/v1/convenios` | 2399 | 2399 | 0 | 0 | 16.62 | 20.83 | 24.79 | 140.4 |
| `LECTURA /api/v1/convenios/{convenioId}` | 2411 | 2411 | 0 | 0 | 14.25 | 17.56 | 21.77 | 114.63 |
| `LECTURA /api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo` | 2387 | 2387 | 0 | 0 | 13.05 | 16.13 | 21.63 | 156.42 |
| `LECTURA /api/v1/gastos` | 2288 | 2288 | 0 | 0 | 29.21 | 36.75 | 44.9 | 155.38 |
| `LECTURA /api/v1/gastos/{gastoId}` | 2395 | 2395 | 0 | 0 | 15.27 | 19.15 | 24.09 | 119.03 |

## Veredicto

El objetivo de RPS se sostuvo y la tasa 5xx está dentro del 0,5 %.

Los errores 5xx y de transporte se listan en el JSON. Los 4xx de confirmación no son 5xx, pero se reportan para no ocultar rechazos de negocio.
