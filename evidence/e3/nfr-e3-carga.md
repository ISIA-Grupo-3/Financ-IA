# Comando

```bash
/home/juan-david/Code/2026-II/ISIA/proyecto/.venv/bin/python scripts/load_test.py --rps 20 --duration 60 --confirm-ratio 0.05 --json-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-carga.json --md-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-carga.md
```

# Salida (exit 0, 60.32 s)

```text
{
  "rpsObjetivo": 20.0,
  "rpsAlcanzado": 20.012,
  "p50Ms": 17.85,
  "p95Ms": 49.66,
  "p99Ms": 72.08,
  "tasa5xx": 0.0,
  "completadas": 1200,
  "objetivoSostenido": true,
  "json": "evidence/e3/nfr-e3-carga.json",
  "markdown": "evidence/e3/nfr-e3-carga.md"
}

```
