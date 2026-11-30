---
name: ddd-bdd-impact
description: >
  Análisis de impacto de cambios de dominio DDD → BDD en FinancIA. Dado un
  agregado, término del glosario, contexto o un renombre, lista las
  invariantes, requisitos y escenarios Gherkin afectados antes de tocar nada.
  Con --apply aplica el renombre en toda la especificación.
  Ejecutar: .venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --agregado Convenio
---

# ddd-bdd-impact — Impacto de cambios de dominio (DDD → BDD)

Permite cambiar el alcance sin reescribir la especificación: dice **qué
tocar** antes de hacer el diff, y el renombre se propaga con `--apply`.

## Cuándo usarlo

- Antes de agregar, mover o renombrar un agregado, término del lenguaje
  ubicuo o bounded context.
- Antes de propagar un cambio de alcance (ej.: nuevo límite de negocio)
  a invariantes, requisitos y escenarios.

## Entrada (exactamente una)

- `--agregado X` — impacto del agregado X (invariantes incluidas)
- `--termino T` — impacto del término del glosario T
- `--contexto C` — impacto del bounded context C
- `--renombrar viejo=nuevo` — plan de renombre (o aplicación con `--apply`)

## Salida

- Invariantes afectadas (id y enunciado) del agregado consultado.
- Requisitos que declaran el agregado/término/contexto (RF y NFR).
- Escenarios etiquetados con `@agg:`/`@bc:` relacionados.
- Coincidencias **por texto** en escenarios y glosario: son candidatos,
  no impactos seguros; **requieren revisión manual** (lección D4: la
  búsqueda léxica produce falsos positivos, p. ej. "convenio" aparece en
  contextos ajenos al agregado Convenio).
- Con `--renombrar ... --apply`: archivos modificados y número de
  reemplazos por archivo.

## Uso

```bash
# Impacto de un agregado:
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --agregado Convenio

# Impacto de un término del glosario:
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --termino "Gastos administrativos"

# Renombre en seco (dry-run):
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --renombrar Donante=Benefactor

# Renombre aplicado:
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --renombrar Donante=Benefactor --apply
```

## Flujo completo con la Skill 2 (rtm-audit)

Cambio de negocio → esta skill lista lo afectado → el equipo (o la IA)
propone el diff → revisión humana → `rtm-audit --write` audita y regenera
la RTM → commit solo con 0 errores.
