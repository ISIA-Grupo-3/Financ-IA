# Contrato: Esquema de tarea dorada (Golden Task)

**Spec**: [spec.md](../spec.md) · **Requisitos**: EV-05, EV-06

Formato YAML de cada tarea del dataset. Esquema de referencia:
`evals/golden/_schema.yaml`. Entidad: TareaDorado en
[data-model.md](../data-model.md).

## Estructura

```yaml
id: T-rf15-tope-admin-exacto        # único, patrón T-[a-z0-9-]+
categoria: regla_negocio             # regla_negocio|defecto|casos_borde|refactor
titulo: Agregar validación de tope administrativo exacto
dificultad: media                     # baja|media|alta (opcional, default media)
enunciado: |
  Agregar al caso de uso confirmar gasto la regla: un gasto administrativo
  cuyo valor deja el acumulado administrativo exactamente en el límite
  pactado se acepta; un céntimo por encima se rechaza con
  LIMITE_ADMINISTRATIVO.
contexto:
  modulos:
    - src/financia/contexts/gestion_fondos/application/confirmar_gasto.py
  requisitos: [RF-15]                # deben existir en requirements.yaml
  invariantes: [INV-CON-04]          # deben existir en domain-model.yaml
  escenarios_gherkin: [gestion_fondos.feature:7]  # archivo:escenario (línea)
criterios:
  - id: C1
    enunciado: El gasto en el límite exacto se confirma y libera el saldo.
    verificacion: pytest             # pytest|grader_determinista|esquema|contrato|heuristica|juez
    comando: "python -m pytest tests/integration/test_rf15_limite_admin.py -q"
    bloqueante: true                  # default true
  - id: C2
    enunciado: El gasto un céntimo por encima se rechaza con LIMITE_ADMINISTRATIVO.
    verificacion: pytest
    comando: "python -m pytest tests/integration/test_rf15_limite_admin.py -q -k excede"
entrada:
  artefacto_candidato: artefactos/T-rf15.patch   # relativo a la tarea
  archivos_base: []                   # vacío = sobre el repositorio actual
esperado: |
  Confirmación aceptada en el límite exacto y rechazo LIMITE_ADMINISTRATIVO
  con Problem Details RFC 9457, sin cambios de contrato OpenAPI.
```

## Reglas de validez (verificadas por `validador_dataset.py`, EV-06)

| # | Regla | Error si falla |
| :--- | :--- | :--- |
| 1 | `id` único y bien formado; `categoria` y `dificultad` del enum. | exit 2 con archivo y campo. |
| 2 | `contexto.requisitos` e `invariantes` existen en el SDD versionado. | exit 2: trazabilidad declarativa rota. |
| 3 | Todo criterio tiene `enunciado`, `verificacion` del enum y `comando` ejecutable (exit 0 cuando el artefacto cumple). | exit 2: criterio no verificable automáticamente. |
| 4 | Dataset: ≥ 20 tareas; ≥ 1 por cada una de las 4 categorías del curso. | exit 2: dataset incompleto. |
| 5 | Tareas de control `T-CTRL-01` (esperado Pass) y `T-CTRL-02` (esperado Fail, prueba engañosa) existen. | exit 2: pipeline no validable. |
| 6 | `entrada.artefacto_candidato` existe en disco cuando la tarea se evalúa. | La tarea se reporta `error` (exit 2 si es la única evaluada). |

## Categorías exigidas (mínimo 1 tarea cada una, ≥ 20 en total)

| Categoría | Carpeta | Qué evalúa |
| :--- | :--- | :--- |
| `regla_negocio` | `evals/golden/reglas/` | Agregar una regla de negocio (invariante, validación). |
| `defecto` | `evals/golden/defectos/` | Corregir un defecto reproducible. |
| `casos_borde` | `evals/golden/casos-borde/` | Generar pruebas para casos borde (límites exactos, vacío, concurrencia). |
| `refactor` | `evals/golden/refactor/` | Refactorizar un módulo sin cambiar comportamiento (suite verde antes y después). |
