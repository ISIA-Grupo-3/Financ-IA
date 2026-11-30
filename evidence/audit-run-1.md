# Evidencia de auditoría — corrida 1

**Skill:** rtm-audit · **Fecha:** 2026-11-30 · **Estado auditado:** RF-05 y
RF-06 usaban el agregado `Convenio` sin declarar el contexto
`GestionFondos` (inconsistencia real generada por IA durante la
elaboración del modelo DDD y los requisitos).

**Tipo de defecto:** inconsistencia real generada por IA (defecto D2 del
informe). La generación por requisito, sin vista global del modelo, omitió
el contexto del agregado compartido.

## Comando

```bash
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py
```

## Salida (real, sobre copia del estado con el defecto)

```text
[A5] asistencia_ia.feature: @bc:GestionFondos no está en los contextos de Proponer convenio y rubro con saldo resultante
[A5] asistencia_ia.feature: @bc:GestionFondos no está en los contextos de La propuesta no cambia el saldo hasta la confirmación
[A5] registro_gastos.feature: @bc:GestionFondos no está en los contextos de Confirmar gasto aceptando la imputación propuesta
[A5] registro_gastos.feature: @bc:GestionFondos no está en los contextos de Corregir la imputación propuesta y confirmar
[A6] -: RF-05 usa el agregado Convenio (contexto GestionFondos) sin declarar el contexto
[A6] -: RF-06 usa el agregado Convenio (contexto GestionFondos) sin declarar el contexto

Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 6
```

## Detección

Regla **A6** (agregado usado sin declarar su contexto) como detección
principal; la regla A5 corrobora desde los escenarios. Salida de código 1
(auditoría fallida).

## Corrección aplicada

Se agregó `GestionFondos` a `contexto` de RF-05 y RF-06 en
`docs/specs/sdd/requirements.yaml`. Ver `audit-run-2.md` y `audit-run-3.md`.
