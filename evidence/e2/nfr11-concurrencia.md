# NFR-11 — Concurrencia de Confirmaciones (C12)

**Fecha:** 2026-12-07T18:35:21.460246+00:00  
**Base URL:** `http://127.0.0.1:8000`  
**Organización:** `5ff0fef0-565b-4282-8791-5444a4669fe4`  
**Rubro:** `42ae19d8-7a2b-4a59-bbf2-90fc3a986e26`  

## Preparación

| Dato | Valor |
| :--- | ---: |
| Confirmaciones simultáneas | 50 |
| Saldo del Rubro para | 10 Gastos |
| Valor de cada Gasto | 100000.00 |
| Tope del Rubro | 1000000.00 |
| Desfase máximo de arranque | 25.565 ms |

## Resultado

| Métrica | Valor |
| :--- | ---: |
| Aceptadas (200) | 10 |
| Rechazadas | 40 |
| Códigos | {"null": 10, "SOBRE_EJECUCION": 40} |
| Saldo final | 0.00 |
| Ejecutado | 1000000.00 |
| Versión del Convenio | 10 |
| Eventos GastoConfirmado | 10 |
| Auditorías confirmar_gasto | 10 |
| P50 / P95 / P99 | 420.19 / 644.24 / 662.5 ms |

## Aserciones

| Aserción | Resultado |
| :--- | :--- |
| `aceptadas10` | PASS |
| `rechazadas40` | PASS |
| `todasRechazadas409` | PASS |
| `todasSobreEjecucion` | PASS |
| `saldoFinalCero` | PASS |
| `ejecutadoIgualTope` | PASS |
| `version10` | PASS |
| `eventos10` | PASS |
| `auditorias10` | PASS |
| `sin5xx` | PASS |

## Veredicto

**PASS.** 10 Confirmaciones aceptadas y 40 rechazadas con `SOBRE_EJECUCION`; el Rubro no quedó negativo.
