# Mediciones NFR — Entregable 3

**Fecha**: 2026-12-15 · **Modo**: simulado · **Stack**: rama entregable-3

| NFR | Métrica | Resultado |
| :--- | :--- | :--- |
| NFR-01 | P95 <= 300 ms y P99 <= 800 ms | P95 49.66 ms, P99 72.08 ms — ✅ cumple |
| NFR-02 | P95 <= 6000 ms y P99 <= 10000 ms | P95 45.73 ms, P99 93.8 ms — ✅ cumple |
| NFR-03 | P95 <= 12000 ms y P99 <= 20000 ms | P95 56.27 ms, P99 56.27 ms — ✅ cumple |
| NFR-04 | tasa 5xx <= 0,5 % | tasa 5xx 0.0 — ✅ cumple |
| NFR-06 | script versionado exit 0 | exit 0 — ✅ cumple |
| NFR-11 | script versionado exit 0 | exit 0 — ✅ cumple |
| NFR-05 | — | no medido: Disponibilidad mensual: medición operativa de ventana. |
| NFR-07 | — | no medido: RPO/RTO: simulacro de restauración operativo. |
| NFR-08 | — | no medido: Exactitud de extracción: requiere set etiquetado de 50 soportes. |
| NFR-09 | — | no medido: Fundamentación RAG: requiere set de referencia evaluado. |
| NFR-10 | — | no medido: TLS/AES: configuración operativa; aislamiento verificado por pytest. |

Las salidas completas por script están en `nfr-e3-*.md` y el consolidado en `nfr-e3.json`. Comando de reproducción:

```bash
medir_nfr_e3.py --duracion 60 --muestras 10 --rps 20
```
