# Evidencia — Pruebas de regresión del auditor (mutaciones M1–M6)

**Skill:** rtm-audit · **Fecha:** 2026-11-30

Las mutaciones M1–M6 se inyectan **sobre una copia** del repositorio
(`docs/specs` copiado a un directorio temporal) y funcionan como pruebas de
regresión del auditor: cada una debe ser detectada por su regla. Comando
base:

```bash
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --root /tmp/financia-audit-XXXX
```

## M1 — Etiqueta `@agg:Factura` (agregado inexistente)

**Mutación:** añadir `@agg:Factura` al escenario "Cargar soporte PDF y
crear gasto Propuesto" (alucinación inyectada).

```text
[A4] registro_gastos.feature: agregado inexistente @agg:Factura
[A5] registro_gastos.feature: @agg:Factura no está en los agregados de Cargar soporte PDF y crear gasto Propuesto
[A9] -: rtm.csv desactualizada respecto a las etiquetas; regenerar con --write
Errores: 3
```

**Detectada por:** A4 y A5. ✔

## M2 — Deriva de umbral: P95 300→500 ms y P99 800→900 ms

**Mutación:** cambiar los umbrales del escenario de NFR-01 en
`nfr_rendimiento.feature`.

```text
[A8] -: NFR-01: umbral(es) no verificado(s) en escenarios: 300, 800
Errores: 1
```

**Detectada por:** A8 (versión endurecida). ✔

**Historia del defecto (D3):** la primera versión de la regla A8 solo
exigía que el NFR y el escenario tuvieran "un número"; esta mutación pasó
sin error. La regla se endureció: cada umbral de la métrica y de la
condición de medición debe aparecer verificado en al menos un escenario
etiquetado con ese NFR. Repetida la mutación, se detecta (salida arriba).

## M3 — Escenario de RF-09 borrado

**Mutación:** eliminar el escenario "Declarar sin fundamento cuando el
corpus no cubre la pregunta" (regresión de cobertura).

```text
[A2] -: requisito RF-09 sin escenarios
[A9] -: rtm.csv desactualizada respecto a las etiquetas; regenerar con --write
Requisitos: 15 RF + 11 NFR | Escenarios: 41 en 10 archivos | Cobertura: 96%
Errores: 2
```

**Detectada por:** A2. ✔

## M4 — Etiqueta `@RF-99` (referencia inventada)

**Mutación:** añadir `@RF-99` al escenario "Registrar donante con NIT
válido".

```text
[A3] gestion_fondos.feature: id de requisito inexistente @RF-99
[A9] -: rtm.csv desactualizada respecto a las etiquetas; regenerar con --write
Errores: 2
```

**Detectada por:** A3. ✔

## M5 — Paso sin palabra clave Gherkin

**Mutación:** añadir la línea `el donante aparece en el listado` sin
palabra clave dentro de un escenario de `gestion_fondos.feature`.

```text
[A1] gestion_fondos.feature: paso sin palabra clave Gherkin: 'el donante aparece en el listado'
Errores: 1
```

**Detectada por:** A1. ✔

## M6 — NFR de latencia sin P99

**Mutación:** quitar "P99 ≤ 20.000 ms" de la métrica de NFR-03 en
`requirements.yaml` (ambigüedad en NFR).

```text
[A8] -: NFR-03 (Latencia extracción) sin P95/P99 en la métrica
Errores: 1
```

**Detectada por:** A8. ✔

## Resumen

| Mutación | Regla esperada | ¿Detectada? |
| :--- | :--- | :--- |
| M1: `@agg:Factura` | A4/A5 | Sí |
| M2: P95 300→500, P99 800→900 | A8 (endurecida) | Sí (la primera versión de A8 no la detectó: defecto D3) |
| M3: escenario de RF-09 borrado | A2 | Sí |
| M4: `@RF-99` | A3 | Sí |
| M5: paso sin palabra clave | A1 | Sí |
| M6: NFR sin P99 | A8 | Sí |

Las mutaciones que alteran etiquetas o escenarios disparan además A9
(RTM desactualizada), lo cual es correcto: la RTM se deriva de las
etiquetas. La salida de la auditoría sobre el repositorio real permanece
en **0 errores**.
