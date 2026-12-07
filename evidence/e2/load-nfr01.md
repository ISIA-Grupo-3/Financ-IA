# Prueba de carga NFR-01 / NFR-04 (C12)

**Fecha:** 2026-12-07T18:35:06.027700+00:00  
**Base URL:** `http://127.0.0.1:8000`  
**Comando base:** `scripts/load_test.py --rps 20.0 --duration 60.0`

## Configuración

| Parámetro | Valor |
| :--- | :--- |
| RPS objetivo | 20.0 |
| Duración objetivo | 60.0 s |
| Peticiones programadas | 1200 |
| Mezcla | 95 % lectura / 5 % confirmación |
| Máx. en vuelo | 200 |
| Dataset | 50 ESAL, 100 Convenios, 500 Gastos |

## Resultado global

| Métrica | Resultado |
| :--- | ---: |
| Completadas | 1200 |
| Exitosas 2xx | 1200 |
| Errores 4xx | 0 |
| Errores 5xx | 0 |
| Errores de transporte | 0 |
| Tasa 5xx | 0.000 % |
| Duración real | 59.96 s |
| RPS alcanzado | 20.01 |
| P50 | 12.36 ms |
| P95 | 65.62 ms |
| P99 | 82.12 ms |
| Máximo | 94.83 ms |
| Objetivo sostenido | sí |

## Percentiles por endpoint

| Endpoint | n | 2xx | 4xx | 5xx | P50 ms | P95 ms | P99 ms | Máx. ms |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `CONFIRMACION /api/v1/gastos/{gastoId}/confirmacion` | 60 | 60 | 0 | 0 | 78.94 | 84.85 | 88.06 | 88.06 |
| `LECTURA /api/v1/convenios` | 216 | 216 | 0 | 0 | 13.57 | 19.25 | 24.19 | 52.0 |
| `LECTURA /api/v1/convenios/{convenioId}` | 236 | 236 | 0 | 0 | 11.06 | 12.78 | 25.07 | 94.83 |
| `LECTURA /api/v1/convenios/{convenioId}/rubros/{rubroId}/saldo` | 231 | 231 | 0 | 0 | 10.16 | 12.36 | 38.27 | 48.67 |
| `LECTURA /api/v1/gastos` | 228 | 228 | 0 | 0 | 25.14 | 29.62 | 36.88 | 73.22 |
| `LECTURA /api/v1/gastos/{gastoId}` | 229 | 229 | 0 | 0 | 12.26 | 14.53 | 23.15 | 55.49 |

## Veredicto

El objetivo de RPS se sostuvo y la tasa 5xx está dentro del 0,5 %.

Los errores 5xx y de transporte se listan en el JSON. Los 4xx de confirmación no son 5xx, pero se reportan para no ocultar rechazos de negocio.
