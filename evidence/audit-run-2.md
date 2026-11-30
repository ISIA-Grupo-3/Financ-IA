# Evidencia de auditoría — corrida 2

**Skill:** rtm-audit · **Fecha:** 2026-11-30 · **Estado auditado:** RF-05
corregido; RF-06 aún sin declarar `GestionFondos`.

## Comando

```bash
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py
```

## Salida (real, sobre copia del estado intermedio)

```text
[A5] registro_gastos.feature: @bc:GestionFondos no está en los contextos de Confirmar gasto aceptando la imputación propuesta
[A5] registro_gastos.feature: @bc:GestionFondos no está en los contextos de Corregir la imputación propuesta y confirmar
[A6] -: RF-06 usa el agregado Convenio (contexto GestionFondos) sin declarar el contexto

Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 3
```

## Detección

La corrección parcial de RF-05 redujo los errores de 6 a 3: quedan los de
RF-06 (regla A6 y su corroboración A5). El auditor acota exactamente qué
falta por corregir.
