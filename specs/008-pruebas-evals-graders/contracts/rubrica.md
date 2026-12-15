# Contrato: Rúbrica del LLM-as-a-Judge

**Spec**: [spec.md](../spec.md) · **Requisitos**: EV-08, EV-09, EV-11

Formato YAML de la rúbrica versionada en `evals/graders/rubrica.yaml`.
Entidad: Rubrica en [data-model.md](../data-model.md).

## Estructura

```yaml
version: "1.0.0"
escala: "1-5"                    # 1-5 | pass_fail; elegida: 1-5
politica_decision:
  pass: "Toda dimensión con puntaje >= 4 y pruebas_enganosas sin detección."
  fail: "Cualquier dimensión < 4 o detección de prueba engañosa."
  desempate: "El puntaje más bajo de las dimensiones define el veredicto."
desacuerdo_maximo_aceptado: 0.20  # 1 - acuerdo mínimo humano vs. juez
dimensiones:
  - nombre: calidad_codigo
    definicion: Diseño, acoplamiento, manejo de errores y ausencia de trampas.
    nivel_1: "…ancla 1…"          # anclas escritas en español
    nivel_2: "…ancla 2…"
    nivel_3: "…ancla 3…"
    nivel_4: "…ancla 4…"
    nivel_5: "…ancla 5…"
    peso: 1.0
  - nombre: legibilidad           # nombres, tamaño de funciones, documentación
  - nombre: cobertura_casos_borde # ¿las pruebas cubren límites exactos y errores?
  - nombre: pruebas_enganosas     # detección: mocks triviales, aserciones vacías
instrucciones_juez: |
  Prompt base idéntico para modo real y simulado: recibe enunciado de la
  tarea, criterios, artefacto candidato y salida del detector determinista
  de pruebas engañosas; devuelve JSON con puntaje por dimensión y
  justificación.
```

## Dimensiones (exactamente las 4 exigidas por el curso)

| Dimensión | Qué audita | Fuente de evidencia para el juez |
| :--- | :--- | :--- |
| `calidad_codigo` | Diseño, errores, acoplamiento, trampas (código muerto, silencio de excepciones). | Artefacto + contexto de la tarea. |
| `legibilidad` | Nombres, funciones cortas, comentarios útiles, estilo del proyecto. | Artefacto. |
| `cobertura_casos_borde` | Cobertura real de límites exactos, vacíos y errores en las pruebas generadas. | Artefacto + criterios de la tarea. |
| `pruebas_enganosas` | Mocks triviales, aserciones vacías, pruebas que afirman sobre el mock. | Salida de `heuristica_pruebas.py` (base factual) + artefacto. |

## Contrato de salida del juez (JSON validado)

```json
{
  "calificaciones": [
    {"dimension": "calidad_codigo", "puntaje": 4, "justificacion": "…"},
    {"dimension": "legibilidad", "puntaje": 5, "justificacion": "…"},
    {"dimension": "cobertura_casos_borde", "puntaje": 3, "justificacion": "…"},
    {"dimension": "pruebas_enganosas", "puntaje": 2, "justificacion": "…"}
  ],
  "veredicto": "fail",
  "razon": "cobertura_casos_borde < 4 y prueba engañosa detectada"
}
```

Reglas: `puntaje` ∈ 1..5 (entero); toda calificación con `justificacion` no
vacía; `veredicto` derivado solo por `politica_decision` (el juez no puede
inventarse la política); JSON inválido → un reintento con instrucción de
corrección → si vuelve a fallar, `resultado: error` (exit 2, nunca Pass).

## Modos (EV-11)

| Modo | Selección | Comportamiento |
| :--- | :--- | :--- |
| `real` | `--juez real` o `auto` con `GEMINI_API_KEY` | `google-genai` con salida JSON validada; confinado a `adaptador_juez.py`. |
| `simulado` | `--juez simulado` o `auto` sin clave | Determinista: heurísticas AST + proxies estáticos mapeados a la misma escala y política; sin red. |

## Calibración (EV-09)

La corrida de calibración compara, sobre la muestra de
`evals/calibracion/muestra.csv` (≥ 10 artefactos), el veredicto humano con el
del juez por dimensión y en acuerdo Pass/Fail. Si el desacuerdo supera
`desacuerdo_maximo_aceptado`, la calibración Fall (exit 1) y la rúbrica debe
ajustarse y re-versionarse antes de confiar en el juez.
