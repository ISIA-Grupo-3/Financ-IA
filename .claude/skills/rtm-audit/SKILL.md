---
name: rtm-audit
description: >
  Auditor determinista de la especificación SDD/BDD de FinancIA. Verifica los
  archivos docs/specs/sdd/*.yaml y docs/specs/features/*.feature contra las
  reglas A1–A9 y regenera la matriz de trazabilidad (RTM) desde las
  etiquetas. Usar antes de todo commit: el commit solo se hace con 0 errores.
  Ejecutar: .venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write
---

# rtm-audit — Auditoría de la especificación y regeneración de la RTM

Verificador determinista y externo al modelo que generó el contenido.
No usa IA: todas las reglas son verificables en código.

## Cuándo usarlo

- Después de crear o modificar cualquier archivo de `docs/specs/`.
- Antes de todo commit (regla de la constitución: commit solo con 0 errores).
- Tras aplicar un cambio de alcance propagado con `ddd-bdd-impact`.

## Entrada

- `docs/specs/sdd/domain-model.yaml` (contextos, agregados, invariantes, glosario)
- `docs/specs/sdd/requirements.yaml` (RF y NFR con contexto, agregados y términos)
- `docs/specs/features/*.feature` (escenarios Gherkin etiquetados)
- `docs/specs/rtm.csv` (para la regla A9)

## Reglas

| Regla | Verifica |
|-------|----------|
| A1 | Sintaxis Gherkin: `# language: es`, `Funcionalidad:`, cada escenario con pasos y cada paso con palabra clave (Dado/Cuando/Entonces/Y/E/Pero) |
| A2 | Ningún requisito (RF o NFR) queda sin escenario |
| A3 | Todo escenario tiene etiqueta de requisito y ningún id es inexistente (p. ej. `@RF-99`) |
| A4 | Ninguna etiqueta `@agg:` o `@bc:` referencia un agregado o contexto inexistente (alucinado) |
| A5 | El escenario no sale del alcance de su requisito: sus `@agg`/`@bc` deben estar declarados en el requisito |
| A6 | Ningún agregado se usa sin declarar el contexto al que pertenece (ni en requisitos ni en escenarios) |
| A7 | Ningún término declarado en un requisito está fuera del lenguaje ubicuo (glosario de domain-model.yaml) |
| A8 | Todo NFR tiene números; los de latencia definen P95 y P99; y cada umbral del NFR aparece verificado en al menos un escenario etiquetado con ese NFR |
| A9 | La RTM (rtm.csv) está actualizada respecto a las etiquetas |

## Uso

```bash
# Auditoría (sin tocar archivos):
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py

# Auditoría + regeneración de rtm.csv y rtm.md:
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write

# Salida JSON (para pipelines):
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --json

# Auditar una copia (mutaciones de regresión M1–M6):
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --root /tmp/copia-repo
```

Código de salida: `0` si no hay errores, `1` si hay al menos uno.

## Flujo con la Skill 1 (ddd-bdd-impact)

Cambio de negocio → `ddd-bdd-impact` lista lo afectado → diff propuesto →
revisión humana → `rtm-audit --write` audita y regenera la RTM → commit solo
con 0 errores.
