# Especificación SDD/BDD — FinancIA

Artefactos de especificación del Entregable 1 (ISIA 2026-II, Grupo 3).
**Fuente de verdad:** `sdd/domain-model.yaml` y `sdd/requirements.yaml`.
Todo lo demás se deriva de ellos.

| Artefacto | Ubicación | Descripción |
| :--- | :--- | :--- |
| Modelo de dominio | `sdd/domain-model.yaml` | 6 bounded contexts, 8 agregados con invariantes, objetos de valor y glosario (lenguaje ubicuo) |
| Requisitos | `sdd/requirements.yaml` | 15 RF + 11 NFR con contexto, agregados, términos y métricas; supuestos SUP-01..03 |
| Escenarios Gherkin | `features/*.feature` | 42 escenarios en 10 archivos (`# language: es`), etiquetados `@RF-xx/@NFR-xx @agg:X @bc:Y` |
| Diagramas | `diagrams/*.mmd` | Vista de contenedores, mapa de contextos y flujo BPMN del gasto |
| RTM | `rtm.csv`, `rtm.md` | Matriz de trazabilidad **generada desde las etiquetas** (nunca editar a mano) |
| Bitácora de prompts | `prompt-logbook.md` | Técnicas, iteraciones PL-01..PL-06, sesiones por integrante y configuración de Skills/Tools |

## Reglas del proyecto

- Commit solo con **0 errores** de auditoría:
  `rtm-audit --write` (reglas A1–A9).
- Cambios de dominio primero con `ddd-bdd-impact` (Skill 1).
- La RTM nunca se edita a mano (regla A9).

## Comandos

```bash
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write   # auditar + regenerar RTM
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --agregado Convenio
```
