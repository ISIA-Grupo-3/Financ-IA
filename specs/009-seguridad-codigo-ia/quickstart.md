# Quickstart: Seguridad del código generado por IA (Entregable 3, punto 3)

**Branch**: `009-seguridad-codigo-ia` | **Date**: 2026-12-15

## 0. Prerrequisitos

```bash
docker compose up -d db          # PostgreSQL 16 + pgvector en localhost:5432
uv venv && uv pip install -r requirements.txt -r requirements-dev.txt
export PYTHONPATH=src
```

## 1. Modelado de amenazas

Leer [`threat-model.md`](threat-model.md): 4 vectores críticos (V1 control de
acceso roto, V2 inyección, V3 secretos, V4 dependencias), STRIDE por elemento
y matriz de exposición por endpoint/contexto.

## 2. Batería de pruebas negativas (20)

```bash
.venv/bin/python -m pytest tests/security -m seg -q
```

**Esperado:** `20 passed` en ~30–60 s contra el stack endurecido. Cada prueba
declara `@pytest.mark.seg("SEG-xx")` y su vector (V1..V4) en el docstring.

## 3. Auditoría de dependencias

```bash
.venv/bin/python scripts/auditar_dependencias.py
```

**Esperado:** `OK: 0 dependencias alucinadas, 0 vulnerabilidades conocidas`
(modo `pip-audit` con red o `snapshot` offline con fecha de corte). Exit 0.

## 4. Trazabilidad

```bash
.venv/bin/python scripts/verificar_trazabilidad_pruebas.py
```

**Esperado:** 0 huérfanas (las 20 de seguridad cuentan como trazadas vía
`seg("SEG-xx")`), 24/24 escenarios Must.

## 5. Verificación integrada (grader determinista del spec 008)

```bash
.venv/bin/python evals/graders/grader_determinista.py --repo
```

**Esperado:** todas las verificaciones `[pass]`, incluida la nueva
`audit_dependencias`; la suite de seguridad corre dentro de
`pruebas_pytest_cobertura_80`.

## 6. Gates de commit

```bash
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write   # 0 errores
.venv/bin/python skills/arch-guard/scripts/arch_guard.py                 # 0 violaciones
```

## 7. Evidencia

`evidence/e3/seguridad-antes.md` (ataques V1 triunfando contra el código sin
endurecer), `evidence/e3/seguridad-despues.md` (20/20 en verde),
`evidence/e3/dependencias-audit.md`. Los defectos de seguridad generados por
IA están en la entrada PL-16 de `docs/specs/prompt-logbook-2.md`.
