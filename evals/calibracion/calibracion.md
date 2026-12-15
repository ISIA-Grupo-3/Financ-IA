# Calibración del LLM-as-a-Judge (EV-09)

**Fecha**: 2026-12-15 · **Rúbrica**: 1.0.0 · **Modo**: simulado
**Muestra**: 10 artefactos revisados por el equipo humano (`muestra.csv`, columna `humano_revisor`).

## Matriz de acuerdo

| Tarea | Humano | Juez | Pass/Fail |
| :--- | :--- | :--- | :--- |
| T-CTRL-01 | Pass | Pass | ✅ |
| T-CTRL-02 | Fail | Fail | ✅ |
| T-rn-01-tope-rubro-cero | Pass | Pass | ✅ |
| T-rn-02-porcentaje-admin-cero | Pass | Pass | ✅ |
| T-rn-03-razon-social-minima | Pass | Pass | ✅ |
| T-rn-05-umbral-relevancia-estricto | Pass | Pass | ✅ |
| T-def-01-fecha-actual-en-confirmacion | Pass | Pass | ✅ |
| T-def-02-saldo-disponible-invertido | Pass | Pass | ✅ |
| T-cb-01-limite-administrativo-exacto | Pass | Pass | ✅ |
| T-ref-01-normalizar-porcentaje | Pass | Pass | ✅ |

## Acuerdo cuantitativo

- Acuerdo Pass/Fail: **1.00** (desacuerdo máximo aceptado: 0.20)
- Acuerdo calidad_codigo: 0.90
- Acuerdo legibilidad: 0.90
- Acuerdo cobertura_casos_borde: 0.90
- Acuerdo pruebas_enganosas: 1.00

**Veredicto**: ✅ el juez está calibrado dentro del umbral.

## Nota de calibración

Los veredictos humanos provienen de la revisión del equipo sobre los mismos artefactos con la misma rúbrica; el juez se ejecutó en modo `simulado`. La calibración se repite cuando la rúbrica cambia de versión.
