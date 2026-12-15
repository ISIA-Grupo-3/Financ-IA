# Feature Specification: Pruebas de software y evaluación del proceso asistido por IA (Entregable 3, punto 2)

**Feature Branch**: `008-pruebas-evals-graders`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "Punto 2 del Entregable 3 (ISIA 2026-II): Pruebas de Software y Evaluación del Proceso Asistido por IA (Evals y Graders). Validar tanto el comportamiento del sistema construido (prototipo Entregable 2) como la conﬁabilidad de sus propios ﬂujos de generación asistida por IA. Entregables: (1) Suite de Pruebas Automatizadas del Sistema: pruebas unitarias, de integración y de contrato/API generadas con IA que veriﬁquen los escenarios Gherkin (BDD) y metas de rendimiento de la Entrega 1, alcanzando al menos el 80 % de cobertura sobre la lógica de negocio. (2) Dataset de Evaluación del Proceso (Golden Dataset de Tareas de Ingeniería): conjunto de al menos 20 tareas representativas de desarrollo y mantenimiento sobre el propio sistema (agregar una regla de negocio, corregir un defecto, generar pruebas para casos borde o refactorizar un módulo) con sus criterios de aceptación exactos. (3) Implementación de Graders (jueces automáticos sobre artefactos generados): pipeline automatizado con al menos dos tipos de graders para evaluar el código y las pruebas que produce la IA antes de integrarlos al repositorio: un Grader Determinista / Basado en Reglas y Código (compilación, linters, veriﬁcación de arquitectura por capas, pruebas unitarias y cumplimiento de esquemas/contratos) y un LLM-as-a-Judge con rúbrica explícita (escala deﬁnida, 1 a 5 o Pass/Fail) para auditar calidad de código, legibilidad, cobertura real de casos borde en las pruebas generadas y detección de pruebas engañosas (mocks triviales o aserciones vacías), calibrado frente a revisiones humanas del equipo."

## Contexto y alcance

Esta especificación de realización del Entregable 3 no crea requisitos de producto,
agregados, términos ni umbrales nuevos: el sistema bajo prueba es el prototipo del
Entregable 2, que ya traza los RF-01 a RF-15 y los NFR-01 a NFR-11 de
`docs/specs/sdd/requirements.yaml`. Lo nuevo es la capa de verificación y
evaluación del proceso de ingeniería asistida por IA:

1. **Suite de pruebas automatizadas del sistema** que completa la existente hasta
   cubrir al menos el 80 % de la lógica de negocio, trazando a los escenarios
   Gherkin y a las metas de rendimiento de la Entrega 1.
2. **Golden Dataset** de al menos 20 tareas de ingeniería representativas sobre
   el propio sistema, con criterios de aceptación exactos.
3. **Pipeline de graders** con al menos dos tipos de juez automático
   (determinista y LLM-as-a-Judge) que evalúa el código y las pruebas que
   produce la IA antes de integrarlas al repositorio.

Los requisitos de esta capa se numeran `EV-01` en adelante: son requisitos del
**proceso de ingeniería**, no del producto, por lo que no se agregan a
`docs/specs/sdd/requirements.yaml` ni alteran la RTM del dominio (principio I
de la constitución: la fuente de verdad del producto no cambia).

### Actores

| Actor | Responsabilidad en esta capa |
| :--- | :--- |
| Ingeniero del equipo (verificador) | Ejecuta la suite, el pipeline de evals y los scripts de medición; interpreta reportes. |
| Pipeline de graders (agente automático) | Evalúa cada artefacto generado por IA contra reglas deterministas y rúbrica; emite veredicto Pass/Fail con evidencia. |
| Revisor humano del equipo | Calibra al LLM-as-a-Judge contra su propio juicio; decide la integración final de artefactos. |
| Agente de IA (generador) | Produce código y pruebas sobre las tareas del Golden Dataset; nunca integra sin veredicto favorable. |

### Trazabilidad con la Entrega 1

- Escenarios Gherkin: los 42 escenarios de `docs/specs/features/*.feature`
  (etiquetados `@RF-xx/@NFR-xx @agg:X @bc:Y`).
- Metas de rendimiento: NFR-01 (P95 ≤ 300 ms, P99 ≤ 800 ms a 20 RPS),
  NFR-02 (asistente P95 ≤ 6.000 ms), NFR-03 (extracción P95 ≤ 12.000 ms),
  NFR-04 (5xx ≤ 0,5 %), NFR-08 (exactitud de extracción) y NFR-09
  (fundamentación RAG), medidos con los scripts versionados de la Entrega 2.
- Reglas constitucionales heredadas: E2-04 (pruebas trazables, todo escenario
  Must con prueba) y E2-05 (medición reproducible de NFR con evidencia).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Suite de pruebas automatizadas con ≥ 80 % de cobertura de la lógica de negocio (Priority: P1)

Como ingeniero del equipo quiero una suite de pruebas unitarias, de integración
y de contrato/API que verifique los escenarios Gherkin (BDD) y las metas de
rendimiento de la Entrega 1, con al menos el 80 % de cobertura sobre la lógica
de negocio, para confiar en cada cambio sin verificación manual exhaustiva.

**Why this priority**: sin una suite completa y medible no hay línea base sobre
la cual evaluar los artefactos que genere la IA; el resto del punto 2 depende de
ella.

**Independent Test**: se puede probar ejecutando la suite completa y el reporte
de cobertura con un solo comando, y verificando que (a) la cobertura de las
capas de dominio y aplicación de los seis bounded contexts y del servidor MCP es
≥ 80 %, (b) todo escenario Gherkin de requisito Must tiene al menos una prueba
asociada y (c) la corrida deja evidencia reproducible.

**Requisitos e invariantes**: EV-01, EV-02, EV-03, EV-04; reglas E2-04, E2-05.

**Acceptance Scenarios**:

1. **Given** el repositorio en la rama del Entregable 3, **When** el ingeniero
   ejecuta la suite completa con un solo comando, **Then** todas las pruebas
   pasan y el comando termina con código de salida 0.
2. **Given** la suite ejecutada, **When** se genera el reporte de cobertura
   sobre las capas de dominio y aplicación de los seis bounded contexts y del
   servidor MCP, **Then** la cobertura de líneas es ≥ 80 % (EV-01).
3. **Given** los 42 escenarios Gherkin de la Entrega 1, **When** se cruza la
   trazabilidad de la suite, **Then** el 100 % de los escenarios de requisitos
   `Must` tiene al menos una prueba automatizada asociada y ninguna prueba
   queda sin RF/NFR declarado (EV-02, EV-03, E2-04).
4. **Given** las metas de rendimiento NFR-01, NFR-02, NFR-03 y NFR-04, **When**
   se ejecutan los scripts de medición versionados, **Then** cada medición
   produce evidencia reproducible con fecha, comando y salida en el directorio
   de evidencia del Entregable 3 (EV-04, E2-05).
5. **Given** una prueba que deja de declarar su RF/NFR en nombre o metadatos,
   **When** se ejecuta la verificación de trazabilidad, **Then** la suite
   falla y bloquea el commit (EV-02, E2-04).
6. **Given** una mutación que rompe una invariante de agregado (por ejemplo,
   aceptar un gasto que sobre-ejecuta un Rubro), **When** se ejecuta la suite,
   **Then** al menos una prueba falla; la suite detecta el 100 % de las
   invariantes `INV-xxx` mutadas en la muestra de verificación.

---

### User Story 2 - Golden Dataset de tareas de ingeniería con criterios de aceptación exactos (Priority: P2)

Como ingeniero del equipo quiero un dataset versionado de al menos 20 tareas
representativas de desarrollo y mantenimiento sobre el propio sistema
FinancIA, cada una con criterios de aceptación exactos, para evaluar de forma
repetible qué tan bien la IA ejecuta el trabajo de ingeniería real.

**Why this priority**: es el insumo que los graders juzgan; sin tareas con
criterios exactos no hay evaluación objetiva del proceso, solo impresiones.

**Independent Test**: se puede probar listando el dataset versionado y
verificando que contiene ≥ 20 tareas, que cada tarea declara enunciado,
contexto, criterios de aceptación exactos y artefactos de entrada esperados, y
que al menos una tarea de cada categoría es ejecutable de extremo a extremo por
el pipeline.

**Requisitos e invariantes**: EV-05, EV-06.

**Acceptance Scenarios**:

1. **Given** el dataset versionado en el repositorio, **When** el ingeniero lo
   inspecciona, **Then** contiene al menos 20 tareas y cada una declara
   identificador, categoría, enunciado, contexto del sistema afectado y
   criterios de aceptación exactos (EV-05).
2. **Given** las categorías exigidas por el curso, **When** se agrupan las
   tareas, **Then** el dataset incluye al menos una tarea de: agregar una regla
   de negocio, corregir un defecto, generar pruebas para casos borde y
   refactorizar un módulo (EV-05).
3. **Given** una tarea del dataset, **When** el pipeline la ejecuta, **Then**
   sus criterios de aceptación son verificables automáticamente por al menos
   un grader sin intervención humana (EV-06).
4. **Given** una tarea con criterio de aceptación ambiguo (no verificable
   automáticamente), **When** se valida el dataset, **Then** la validación
   falla e identifica la tarea y el criterio ambiguo (EV-06).
5. **Given** el dataset completo, **When** se ejecuta sobre el sistema sin
   claves de proveedor externo, **Then** la ejecución de las tareas es
   reproducible en modo simulado determinista.

---

### User Story 3 - Pipeline de graders: juez determinista y LLM-as-a-Judge calibrado (Priority: P3)

Como equipo quiero un pipeline automatizado con al menos dos tipos de graders
que evalúen el código y las pruebas que produce la IA antes de integrarlas al
repositorio — un juez determinista basado en reglas y código, y un
LLM-as-a-Judge con rúbrica explícita calibrado frente a revisión humana — para
integrar solo artefactos verificados.

**Why this priority**: consume el Golden Dataset y la suite; es el veredicto
final del proceso y requiere que los dos entregables anteriores existan.

**Independent Test**: se puede probar ejecutando el pipeline sobre una tarea del
dataset con un artefacto bueno y uno malo (por ejemplo, con una prueba engañosa
de aserciones vacías), y verificando que el grader determinista y el
LLM-as-a-Judge emiten veredicto Pass para el bueno y Fail para el malo, con
evidencia reproducible del resultado.

**Requisitos e invariantes**: EV-07, EV-08, EV-09, EV-10, EV-11; principio V
de la constitución (verificación determinista externa a quien generó).

**Acceptance Scenarios**:

1. **Given** un artefacto de código generado por IA, **When** el grader
   determinista lo evalúa, **Then** ejecuta compilación, linters, verificación
   de arquitectura por capas, pruebas unitarias y cumplimiento de
   esquemas/contratos, y emite un veredicto Pass/Fail por verificación con la
   salida de cada una (EV-07).
2. **Given** una prueba generada por IA con mocks triviales o aserciones
   vacías, **When** el LLM-as-a-Judge la evalúa contra la rúbrica, **Then** la
   marca como prueba engañosa y el veredicto del artefacto es Fail (EV-08).
3. **Given** un artefacto generado por IA, **When** el LLM-as-a-Judge lo
   evalúa, **Then** produce una calificación en escala definida (1 a 5 o
   Pass/Fail) por dimensión de la rúbrica: calidad de código, legibilidad,
   cobertura real de casos borde y presencia de pruebas engañosas, con
   justificación por calificación (EV-08).
4. **Given** una muestra de artefactos revisados por el equipo humano, **When**
   se comparan los veredictos humanos con los del LLM-as-a-Judge, **Then** el
   acuerdo se documenta con la matriz de calibración y el desacuerdo máximo
   aceptado queda definido en la rúbrica (EV-09).
5. **Given** una corrida completa del pipeline sobre el dataset, **When**
   termina, **Then** se genera un reporte con la tasa de aprobación de
   artefactos por tarea, por grader y por dimensión de la rúbrica, versionado
   en el repositorio (EV-10).
6. **Given** el pipeline completo, **When** se ejecuta sin claves de proveedor
   externo, **Then** el grader determinista opera igual y el LLM-as-a-Judge
   degrada a modo simulado determinista, dejando el pipeline reproducible con
   un solo comando (EV-11).
7. **Given** un artefacto con veredicto Fail de cualquier grader, **When** se
   intenta integrar al repositorio, **Then** la integración se bloquea hasta
   que el artefacto se corrige o el revisor humano documenta la excepción
   (principio V).

---

### Edge Cases

- Cobertura exactamente en 80,0 %: cumple; 79,9 %: falla y bloquea (EV-01).
- Escenario Gherkin de requisito Should sin prueba: no bloquea el commit pero
  se reporta en la brecha de cobertura BDD (E2-04 solo exige Must).
- Tarea del dataset cuyo criterio de aceptación no es verificable
  automáticamente: la validación del dataset falla e identifica la tarea
  (EV-06).
- Prueba que declara un RF/NFR inexistente o que no existe en
  `requirements.yaml`: la verificación de trazabilidad falla (EV-02).
- Artefacto que pasa el grader determinista pero contiene una prueba engañosa:
  el LLM-as-a-Judge debe rechazarlo (los dos graders son complementarios, no
  alternativos) (EV-08).
- LLM-as-a-Judge sin clave de proveedor: degrada a modo simulado determinista
  con la misma rúbrica; nunca se salta la evaluación (EV-11).
- Empate o calificación límite en la rúbrica (por ejemplo, 3 sobre 5 con umbral
  Pass en ≥ 3): la política de decisión es determinista y está escrita en la
  rúbrica (EV-08).
- Grader que no puede ejecutarse (herramienta faltante): el pipeline falla de
  forma explícita; nunca reporta Pass por omisión (EV-07).

## Requirements *(mandatory)*

### Functional Requirements

Los requisitos de esta especificación se numeran `EV-xx` (evaluación del
proceso). No son requisitos de producto: no se agregan a
`docs/specs/sdd/requirements.yaml` ni modifican agregados, invariantes o la
RTM del dominio.

- **EV-01** — La suite de pruebas automatizadas MUST alcanzar una cobertura de
  líneas ≥ 80 % sobre la lógica de negocio: capas de dominio y aplicación de
  los seis bounded contexts del prototipo y la lógica de negocio del servidor
  MCP. La medición MUST ser reproducible con un solo comando y dejar reporte
  versionado.
- **EV-02** — Toda prueba automatizada MUST declarar en su nombre o metadatos
  el RF o NFR que verifica, existente en `docs/specs/sdd/requirements.yaml`;
  una prueba sin trazabilidad MUST bloquear el commit (hereda E2-04).
- **EV-03** — El 100 % de los escenarios Gherkin cuyos requisitos tienen
  prioridad `Must` MUST tener al menos una prueba automatizada asociada; la
  brecha restante (escenarios Should) MUST reportarse sin bloquear (hereda
  E2-04).
- **EV-04** — Las metas de rendimiento de la Entrega 1 (NFR-01, NFR-02, NFR-03,
  NFR-04, NFR-08, NFR-09) MUST verificarse con scripts versionados y su
  medición MUST dejar evidencia reproducible con fecha, comando y salida
  (hereda E2-05).
- **EV-05** — El Golden Dataset MUST contener al menos 20 tareas de ingeniería
  sobre el propio sistema, versionadas en el repositorio, cubriendo al menos
  las categorías: agregar una regla de negocio, corregir un defecto, generar
  pruebas para casos borde y refactorizar un módulo; cada tarea MUST declarar
  identificador, categoría, enunciado, contexto y criterios de aceptación
  exactos.
- **EV-06** — Cada criterio de aceptación del Golden Dataset MUST ser
  verificable automáticamente por al menos un grader; la validación del dataset
  MUST fallar e identificar toda tarea con criterio ambiguo o no verificable.
- **EV-07** — El pipeline MUST incluir un grader determinista basado en reglas
  y código que ejecute, como mínimo: compilación, linters, verificación de
  arquitectura por capas, pruebas unitarias y cumplimiento de
  esquemas/contratos; cada verificación MUST producir un veredicto Pass/Fail
  con su salida. Un grader que no puede ejecutarse MUST fallar explícitamente,
  nunca reportar Pass por omisión.
- **EV-08** — El pipeline MUST incluir un LLM-as-a-Judge con rúbrica explícita
  de escala definida (1 a 5 o Pass/Fail) que audite calidad de código,
  legibilidad, cobertura real de casos borde en las pruebas generadas y
  detección de pruebas engañosas (mocks triviales o aserciones vacías), con
  justificación por calificación y política de decisión determinista escrita
  en la rúbrica.
- **EV-09** — El LLM-as-a-Judge MUST estar calibrado frente a revisiones
  humanas del equipo: la matriz de acuerdo humano vs. juez sobre una muestra
  de artefactos MUST quedar documentada en el repositorio con el desacuerdo
  máximo aceptado definido en la rúbrica.
- **EV-10** — Cada corrida del pipeline MUST generar un reporte versionado con
  la tasa de aprobación de artefactos por tarea, por grader y por dimensión de
  la rúbrica, además de los resultados cuantitativos exigidos por el curso
  (tasa de aprobación, cumplimiento de métricas P95/P99 y calibración humano
  vs. juez).
- **EV-11** — El pipeline MUST ser reproducible con un solo comando y MUST
  operar sin claves de proveedor externo: el grader determinista sin cambios y
  el LLM-as-a-Judge degradando a modo simulado determinista con la misma
  rúbrica.
- **EV-12** — Un artefacto generado por IA con veredicto Fail de cualquier
  grader MUST bloquear su integración al repositorio hasta su corrección o
  hasta que el revisor humano documente la excepción (principio V de la
  constitución).

### Key Entities

Entidades nuevas del proceso de evaluación; no pertenecen al modelo de dominio
del producto y no se agregan a `docs/specs/sdd/domain-model.yaml`.

- **TareaDorado** (Golden Task): unidad de evaluación del proceso; atributos:
  identificador, categoría (regla de negocio, defecto, pruebas de casos borde,
  refactorización), enunciado, contexto del sistema afectado, criterios de
  aceptación y artefactos de entrada. Relación 1..N con CriterioAceptacion.
- **CriterioAceptacion**: enunciado exacto y verificable automáticamente por
  al menos un grader; pertenece a una TareaDorado.
- **Rubrica**: definición versionada de las dimensiones que juzga el
  LLM-as-a-Judge (calidad de código, legibilidad, cobertura de casos borde,
  pruebas engañosas), su escala (1 a 5 o Pass/Fail), su política de decisión y
  el desacuerdo máximo aceptado en calibración.
- **VeredictoGrader**: resultado Pass/Fail (o calificación) de un grader sobre
  un artefacto, con justificación y salida de las verificaciones; pertenece a
  una corrida del pipeline.
- **ReporteEvals**: consolidado versionado de una corrida: tasa de aprobación
  por tarea, por grader y por dimensión, y resultados cuantitativos.
- **CalibracionJuez**: matriz de acuerdo entre revisión humana y
  LLM-as-a-Judge sobre una muestra de artefactos, con fecha y participantes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

| Criterio verificable | Requisito | Verificación |
| :--- | :--- | :--- |
| Cobertura de líneas ≥ 80 % sobre dominio + aplicación de los seis contexts y lógica de negocio del servidor MCP. | EV-01 | Comando único de cobertura; reporte versionado en el repositorio. |
| 100 % de escenarios Gherkin `Must` con al menos una prueba automatizada asociada; 0 pruebas sin RF/NFR declarado. | EV-02, EV-03 | Verificación de trazabilidad en la suite; bloquea el commit. |
| NFR-01..04, NFR-08 y NFR-09 medidos con scripts versionados y evidencia reproducible. | EV-04 | Scripts en `scripts/`; evidencia con fecha, comando y salida. |
| Golden Dataset con ≥ 20 tareas, con las 4 categorías del curso y criterios de aceptación exactos. | EV-05 | Validación del dataset; fallo si hay criterios no verificables. |
| Pipeline con 2 tipos de grader operativos; artefacto bueno Pass y artefacto con prueba engañosa Fail. | EV-07, EV-08 | Corrida del pipeline sobre tareas de control; evidencia reproducible. |
| Matriz de calibración humano vs. juez documentada sobre una muestra de artefactos. | EV-09 | Documento versionado con acuerdo y desacuerdo máximo aceptado. |
| Reporte de corrida con tasa de aprobación por tarea, grader y dimensión. | EV-10 | Reporte versionado generado por el pipeline. |
| Pipeline reproducible con un solo comando, sin claves externas (modo simulado). | EV-11 | Ejecución en entorno limpio; mismo resultado determinista. |
| Artefacto con veredicto Fail no integrable sin corrección o excepción documentada. | EV-12 | Regla de integración verificada con un artefacto de control Fail. |

## Fuera de alcance

Quedan explícitamente fuera de este spec (van en specs 009/010):

- Modelado de amenazas STRIDE/OWASP y pruebas negativas de seguridad del punto
  3 del Entregable 3.
- Skills nuevas de verificación/evals/seguridad y el informe de revisión humana
  del punto 4.
- Informe técnico consolidado, rama `entregable-3` y tag `v1.0.0` del punto 5.
- Pruebas end-to-end de la SPA React (la suite cubre API, dominio, aplicación,
  contrato y MCP).
- Fuzzing continuo, pruebas de caos o auditoría de dependencias (punto 3).

## Assumptions

- La suite existente del Entregable 2 (116 pruebas en `tests/`) es la línea
  base: se amplía y se instrumenta su cobertura, no se reescribe.
- "Lógica de negocio" para la meta del 80 % son las capas `domain` y
  `application` de `src/financia/contexts/*` y la lógica de negocio de
  `src/financia_mcp`; se excluyen `api`, `infrastructure`, adaptadores y `web/`.
- El LLM-as-a-Judge reutiliza el puerto `LLMProvider` existente: adaptador real
  (Gemini) con clave y adaptador simulado determinista sin clave; la rúbrica es
  idéntica en ambos modos.
- La evidencia del Entregable 3 se versiona en `evidence/e3/` y los artefactos
  del proceso en `evals/` (golden dataset, graders, rúbricas y reportes), según
  la estructura exigida por el punto 5.2 del curso.
- El verificador humano del equipo participa en la calibración del juez sobre
  una muestra acotada (no revisa las 20 tareas completas).
- Los umbrales de la rúbrica (escala, política de decisión y desacuerdo máximo
  aceptado) se fijan en el plan técnico y quedan versionados con la rúbrica.
