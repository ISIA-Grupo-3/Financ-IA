# Comando

```bash
/home/juan-david/Code/2026-II/ISIA/proyecto/.venv/bin/python scripts/concurrency/nfr11_confirmaciones.py --json-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-concurrencia.json --md-out /home/juan-david/Code/2026-II/ISIA/proyecto/evidence/e3/nfr-e3-concurrencia.md
```

# Salida (exit 0, 3.08 s)

```text
{
  "aceptadas": 10,
  "rechazadas": 40,
  "codigos": {
    "null": 10,
    "SOBRE_EJECUCION": 40
  },
  "saldoDisponible": "0.00",
  "version": 10,
  "eventos": 10,
  "asserts": {
    "aceptadas10": true,
    "rechazadas40": true,
    "todasRechazadas409": true,
    "todasSobreEjecucion": true,
    "saldoFinalCero": true,
    "ejecutadoIgualTope": true,
    "version10": true,
    "eventos10": true,
    "auditorias10": true,
    "sin5xx": true
  }
}

```
