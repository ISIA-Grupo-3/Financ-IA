# Corrida oficial de la Skill `seg-code-audit` (SK-07)

- **Fecha**: 2026-12-15
- **Comando**: `.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py` (modo offline)
- **Skill**: `skills/seg-code-audit/` (spec 010, punto 4 del Entregable 3)
- **Regla**: E2-05 (evidencia con fecha, comando y salida)

## Salida real

```text
seg-code-audit — modo offline
  [PASS] bateria_seguridad (pytest)
  [PASS] dependencias (snapshot)
  [PASS] secretos (git+regex)
      archivos rastreados: 535
OK: auditoría de seguridad del código IA en verde.
```

Exit code: 0.

## Lectura

- `bateria_seguridad` PASS: las 20 pruebas negativas del spec 009 en verde (requiere el stack del README §2).
- `dependencias` PASS: modo `snapshot` (offline, determinista), 26 paquetes verificados, 0 hallazgos, fecha de corte 2026-12-15.
- `secretos` PASS: 535 archivos versionados rastreados, 0 credenciales con formato real, `.env` ignorado por git, `.env.example` solo placeholders.
- Mutación de regresión M1 (token AWS inyectado detectado por el barrido Y por la regresión `test_seg_v3`) y revisión humana: `skills/seg-code-audit/REVISION.md`.
