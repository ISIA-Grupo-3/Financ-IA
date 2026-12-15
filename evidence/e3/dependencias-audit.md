# Auditoría de dependencias (Entregable 3, punto 3 — SEG-10)

- **Fecha:** 2026-12-15
- **Comando (modo con red):** `.venv/bin/python scripts/auditar_dependencias.py --json`
- **Comando (modo offline):** `.venv/bin/python scripts/auditar_dependencias.py --offline --json`
- **Entradas:** `requirements.txt`, `requirements-dev.txt`,
  `evals/seguridad/snapshot-dependencias.json` (fecha de corte 2026-12-15).
- **Intérprete:** Python 3.14 del `.venv` del repositorio.

## Hallazgo real corregido antes de la corrida oficial

`pip-audit` reportó que **pytest 8.4.2** estaba afectado por
**PYSEC-2026-1845 / CVE-2025-71176 / GHSA-6w46-j5rx-g56g** (patrón de
directorios `/tmp/pytest-of-{user}` en UNIX; DoS local y posible escalamiento).
Se actualizó `requirements-dev.txt` a `pytest>=9.0.3,<10` y
`pytest-asyncio>=1.5,<2`; el entorno quedó con pytest 9.2.0 y
pytest-asyncio 1.5.0. La suite completa siguió en verde tras la actualización.

## Corrida oficial (modo `pip-audit`)

```text
$ .venv/bin/python scripts/auditar_dependencias.py --json
{
  "fecha": "2026-12-15",
  "modo": "pip-audit",
  "fecha_corte": null,
  "paquetes_verificados": 26,
  "hallazgos": [],
  "no_medido": false,
  "motivo": null
}
exit=0
```

## Corrida reproducible sin red (modo `snapshot`)

```text
$ .venv/bin/python scripts/auditar_dependencias.py --offline --json
{
  "fecha": "2026-12-15",
  "modo": "snapshot",
  "fecha_corte": "2026-12-15",
  "paquetes_verificados": 26,
  "hallazgos": [],
  "no_medido": false,
  "motivo": null
}
exit=0
```

## Lectura

- **Anti-alucinación:** los 26 requirements declarados resuelven a
  distribuciones instaladas y satisfacen su rango (0 `paquete_no_instalado`,
  0 `version_fuera_de_rango`). Un nombre inventado en los requirements haría
  fallar el script con exit 1.
- **CVEs:** 0 vulnerabilidades reportadas por `pip-audit` a la fecha y 0
  coincidencias contra el snapshot versionado. El snapshot vacío es un
  resultado medido, no una omisión: el modo se declara explícitamente.
- **Sin vía de medición:** si `pip-audit` no está instalado y no hay snapshot,
  el script responde `no_medido: true` con su motivo y exit 1 (nunca Pass por
  omisión). La corrida oficial tuvo red y `pip-audit` 2.10.1.
