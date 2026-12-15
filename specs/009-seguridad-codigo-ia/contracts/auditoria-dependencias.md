# Contrato: Auditoría de dependencias (SEG-10)

**Branch**: `009-seguridad-codigo-ia` | **Date**: 2026-12-15

## Comando

```bash
.venv/bin/python scripts/auditar_dependencias.py
```

## Entradas

| Entrada | Fuente |
| :--- | :--- |
| Paquetes declarados | `requirements.txt`, `requirements-dev.txt` (una dependencia por línea, rangos permitidos) |
| Paquetes instalados | `importlib.metadata` del venv que ejecuta el script |
| CVEs conocidos | `pip-audit` (si está instalado y hay red) o `evals/seguridad/snapshot-dependencias.json` (versionado, con `fecha_corte`) |

## Verificaciones y veredicto

| Verificación | Pass si | Fail si |
| :--- | :--- | :--- |
| Anti-alucinación | cada requirement resuelve a una distribución instalada | un requirement no resuelve (paquete alucinado o de nombre inexistente) |
| CVEs (modo pip-audit) | 0 vulnerabilidades reportadas | ≥ 1 vulnerabilidad |
| CVEs (modo snapshot) | 0 versiones instaladas aparecen en el snapshot | una versión instalada tiene CVE en el snapshot |
| Medición | hay vía (pip-audit o snapshot) | sin pip-audit y sin snapshot → "no medido" con su razón (exit 1, nunca Pass por omisión) |

## Salida

- **stdout**: resumen textual (modo, fecha de corte, paquetes verificados,
  hallazgos) + JSON en `--json`.
- **Evidencia**: la corrida oficial se archiva en
  `evidence/e3/dependencias-audit.md` con fecha, comando y salida (E2-05).
- **Exit codes**: `0` sin hallazgos; `1` con hallazgos o "no medido"; `2` si
  no puede ejecutarse (requirements ilegibles).

## Snapshot (fallback offline)

```json
{
  "fecha_corte": "2026-12-15",
  "fuente": "pip-audit 2.9.0 (OSV/PyPI)",
  "vulnerabilidades": [
    {"paquete": "<nombre>", "version": "<rango afectado>", "cve": "...", "fix": "..."}
  ]
}
```

El snapshot se genera con pip-audit con red y se versiona; una corrida offline
declara la `fecha_corte` usada. El snapshot vacío es válido (0 CVEs a la fecha
de corte) pero el modo sigue declarándose como `snapshot`, no como
`pip-audit`.

## Integración (SEG-11)

`evals/graders/grader_determinista.py` agrega la verificación de repo
`audit_dependencias` que invoca este script con el intérprete actual. Un
hallazgo hace Fail el veredicto del repo → bloquea integración (SEG-12).
