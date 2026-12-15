# Comando

```bash
/home/juan-david/Code/2026-II/ISIA/proyecto/.venv/bin/python scripts/resilience/nfr06_llm.py --json-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-resiliencia.json
```

# Salida (exit 0, 7.4 s)

```text
{
  "inicio": "2026-12-15T18:59:45.608029+00:00",
  "esperas_reintento_solicitadas_segundos": [
    1.0,
    2.0,
    4.0
  ],
  "esperas_reales_entre_intentos_segundos": [
    1.002,
    2.004,
    4.006,
    0.001
  ],
  "marcas_tiempo_relativas_segundos": [
    0.0,
    1.002,
    3.006,
    7.012,
    7.013,
    7.015
  ],
  "llamadas_primera_operacion": 4,
  "duracion_primera_operacion_segundos": 7.013,
  "llamadas_despues_segunda_operacion": 5,
  "duracion_segunda_operacion_segundos": 0.002,
  "circuito_abierto": true,
  "fallos_en_ventana": 5,
  "circuito_abierto_restante_segundos": 29.998,
  "aviso_circuito_abierto_ms": 0.94,
  "eventos_evidencia": 6,
  "resultados": [
    "error",
    "error",
    "error",
    "error",
    "error",
    "circuito_abierto"
  ],
  "evidencia": "evidence/e2/llm-calls.jsonl",
  "json": "evidence/e3/nfr-e3-resiliencia.json"
}

```
