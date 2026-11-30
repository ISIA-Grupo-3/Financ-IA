# Evidencia — Cambio de alcance: RF-15 (gastos administrativos)

**Skills:** ddd-bdd-impact (propagación) + rtm-audit (auditoría) ·
**Fecha:** 2026-11-30

**Caso:** RF-15 se agregó como cambio de alcance durante la entrega. El
estado intermedio quedó con el requisito sin escenario y el término
"Gastos administrativos" sin definir en el glosario (regresión detectada
por la Skill 2, reglas A2 y A7).

## 1. Impacto listado con la Skill 1 (ddd-bdd-impact)

```bash
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --agregado Convenio
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --termino "Gastos administrativos"
```

Salida (real, extracto):

```text
== Impacto del agregado Convenio (contexto GestionFondos) ==

Invariantes afectadas:
  - INV-CON-01: La suma de los topes de los rubros es menor o igual al monto del convenio.  [RF-02]
  - INV-CON-02: Lo ejecutado por rubro es menor o igual al tope del rubro; ...  [RF-07, NFR-11]
  - INV-CON-03: No se ejecuta un gasto cuya fecha del soporte esté fuera de la vigencia ...  [RF-07]
  - INV-CON-04: Los gastos administrativos no superan el porcentaje pactado ...  [RF-15]

Requisitos que declaran el agregado:
  - RF-02 / RF-05 / RF-06 / RF-07 / RF-12 / RF-14 / RF-15

Escenarios etiquetados @agg:Convenio:
  - asistencia_ia.feature:24, :33
  - gestion_fondos.feature:29, :38
  - mcp_auditoria.feature:8, :15
  - registro_gastos.feature:24, :33, :43, :52, :61, :78
```

## 2. Estado intermedio auditado con la Skill 2 (regresión)

El diff propuesto por la IA dejó un estado intermedio con RF-15 en
`requirements.yaml` pero sin escenario y sin término en el glosario:

```text
[A2] -: requisito RF-15 sin escenarios
[A7] -: RF-15: término 'Gastos administrativos' fuera del lenguaje ubicuo
[A9] -: rtm.csv desactualizada respecto a las etiquetas; regenerar con --write

Requisitos: 15 RF + 11 NFR | Escenarios: 41 en 10 archivos | Cobertura: 96% | Filas RTM: 41
Errores: 3
```

## 3. Propagación completada

| Artefacto | Cambio |
| :--- | :--- |
| `domain-model.yaml` | Invariante **INV-CON-04** en el agregado Convenio; término "Gastos administrativos" en el glosario |
| `requirements.yaml` | Requisito **RF-15** (Should) con contextos [GestionFondos, EjecucionGastos], agregados [Convenio, Gasto] y términos |
| `registro_gastos.feature` | Escenario "Bloquear gasto administrativo que supera el porcentaje pactado" (`@RF-15 @agg:Convenio @agg:Gasto @bc:GestionFondos @bc:EjecucionGastos`) |
| `rtm.csv` / `rtm.md` | Regeneradas con `--write` |

## 4. Auditoría final

```text
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
```

RF-15 quedó especificado y trazado end-to-end: supuesto → invariante →
requisito → escenario → RTM.
