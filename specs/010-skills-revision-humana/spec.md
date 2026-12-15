# Feature Specification: Skills de verificación/evals/seguridad y revisión humana (Entregable 3, punto 4)

**Feature Branch**: `010-skills-revision-humana`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "Punto 4 del Entregable 3 (ISIA 2026-II): Control sobre la IA (Skills y Revisión Humana). Entregables: (1) Skills de Verificación, Evals y Seguridad: crear al menos dos (2) Skills nuevas enfocadas en generación de pruebas de casos borde, evaluación de calidad de código con rúbricas o auditoría de seguridad en código generado (distintas a las de las Entregadas 1 y 2). (2) Informe de Revisión Humana: documentar con ejemplos reales qué defectos ocultos, pruebas falsas (false positives) o brechas de seguridad generó la IA durante esta etapa y cómo el equipo intervino para corregirlos."

## Contexto y alcance

Esta especificación de realización del Entregable 3 no crea requisitos de producto,
agregados, términos ni umbrales nuevos: el sistema bajo control es el prototipo del
Entregable 2 endurecido por los specs 008 (pruebas/evals) y 009 (seguridad). Lo nuevo
es la capa de **control sobre la IA** del proceso:

1. **Dos Skills nuevas** en `skills/`, distintas a las cuatro existentes
   (`rtm-audit`, `ddd-bdd-impact`, `arch-guard`, `bdd-pytest-sync`), que
   **reutilizan** la infraestructura ya construida — el detector de pruebas
   engañosas, la rúbrica 1-5, la validación de trazabilidad
   `rf()/nfr()/seg()`, la batería `tests/security/` y la auditoría de
   dependencias — sin duplicar verificadores:
   - **`test-quality-guard`**: evaluación de calidad de las **pruebas**
     generadas por IA con rúbrica; envuelve
     `evals/graders/heuristica_pruebas.py` + `evals/graders/rubrica.yaml` +
     la validación de trazabilidad; emite veredicto Pass/Fail por dimensión.
   - **`seg-code-audit`**: auditoría de seguridad del **código generado por
     IA**; envuelve la batería `tests/security/` (spec 009), la auditoría de
     dependencias (`scripts/auditar_dependencias.py`) y un chequeo de
     secretos en código/logs; determinista y sin red.
2. **Informe de Revisión Humana** con ejemplos **reales** ya documentados en
   las bitácoras PL-15 y PL-16: defectos ocultos, falsos positivos de los
   verificadores y brechas de seguridad que generó la IA durante el Entregable
   3, y cómo intervino el equipo. Es insumo directo de la sección 5 del
   informe final del curso.
3. **Integración** de ambas Skills al grader determinista del spec 008 como
   verificaciones más del repositorio, y al flujo de commit.

Los requisitos de esta capa se numeran `SK-01` en adelante: son requisitos del
**proceso de ingeniería**, no del producto, por lo que no se agregan a
`docs/specs/sdd/requirements.yaml` ni alteran la RTM del dominio (principio I
de la constitución: la fuente de verdad del producto no cambia).

### Actores

| Actor | Responsabilidad en esta capa |
| :--- | :--- |
| Agente de IA (generador) | Produce código y pruebas; nunca integra sin veredicto favorable de las Skills y los graders. |
| Skill `test-quality-guard` (verificador) | Evalúa deterministamente la calidad de las pruebas generadas por IA: engaños, trazabilidad y casos borde. |
| Skill `seg-code-audit` (verificador) | Audita deterministamente la seguridad del código generado: batería negativa, dependencias y secretos. |
| Revisor humano del equipo | Revisa la primera versión de cada Skill (registro en `REVISION.md`), interpreta hallazgos y redacta el informe de revisión humana. |
| Grader determinista (verificador) | Ejecuta las dos Skills como verificaciones más del repo; su veredicto bloquea la integración (EV-12). |

### Trazabilidad con las entregas anteriores

- **EV-02/EV-03** (spec 008) y **E2-04**: la dimensión de trazabilidad de
  `test-quality-guard` hereda la política "toda prueba declara su RF/NFR/SEG;
  una prueba sin trazabilidad bloquea".
- **EV-08** (spec 008): la rúbrica 1-5 de `evals/graders/rubrica.yaml` es la
  misma que consume `test-quality-guard`; la Skill aporta la base determinista
  de las dimensiones `pruebas_enganosas` y `cobertura_casos_borde`.
- **SEG-04/SEG-10/SEG-11** (spec 009): `seg-code-audit` orquesta la batería
  `tests/security/`, la auditoría de dependencias y el chequeo de secretos ya
  existentes; no crea una segunda implementación.
- **Principio V** de la constitución: toda salida de IA se valida con un script
  determinista externo al modelo que generó el contenido.
- **E2-05**: la evidencia de cada corrida lleva fecha, comando y salida en
  `evidence/e3/`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Skill `test-quality-guard`: calidad de pruebas IA con rúbrica (Priority: P1)

Como revisor del equipo quiero una Skill determinista que evalúe la calidad de
las pruebas que genera la IA — detección de pruebas engañosas, trazabilidad a
requisitos y cobertura de casos borde, con la rúbrica 1-5 del spec 008 — para
bloquear la integración de pruebas que aparentan verificar sin verificar.

**Why this priority**: es la Skill central del punto 4 del curso ("generación
de pruebas de casos borde, evaluación de calidad con rúbricas"); sin ella, el
LLM-as-a-Judge carece de base factual determinista ampliada al árbol de
pruebas completo.

**Independent Test**: se puede probar ejecutando la Skill con un solo comando
sobre `tests/` y verificando que (a) emite un veredicto Pass/Fail por
dimensión, (b) detecta una prueba engañosa inyectada y una prueba sin
trazabilidad inyectada (mutaciones de regresión), y (c) deja evidencia
reproducible en `evidence/e3/`.

**Requisitos e invariantes**: SK-01, SK-02, SK-03, SK-04; hereda EV-02, EV-08,
E2-04, E2-05.

**Acceptance Scenarios**:

1. **Given** el árbol de pruebas del repositorio, **When** el revisor ejecuta
   `test-quality-guard` con un solo comando, **Then** la Skill evalúa las
   tres dimensiones — pruebas engañosas (vía `heuristica_pruebas.py`),
   trazabilidad `rf()/nfr()/seg()` y casos borde — y emite un veredicto
   Pass/Fail por dimensión con la salida de cada hallazgo (SK-01).
2. **Given** la rúbrica 1-5 versionada (`evals/graders/rubrica.yaml`),
   **When** la Skill califica, **Then** mapea sus hallazgos deterministas a la
   escala de las dimensiones `pruebas_enganosas` y `cobertura_casos_borde`;
   las dimensiones de código (`calidad_codigo`, `legibilidad`) siguen siendo
   del LLM-as-a-Judge y la Skill no las finge (SK-01).
3. **Given** una prueba engañosa (aserción vacía, mock que sustituye la
   unidad) o una prueba sin marcador de requisito, **When** la Skill la
   evalúa, **Then** el veredicto de su dimensión es Fail y el exit code es 1
   (SK-02).
4. **Given** la corrida de la Skill, **When** termina, **Then** deja evidencia
   en `evidence/e3/` con fecha, comando y salida (SK-03, E2-05).
5. **Given** la primera versión de la Skill, **When** el revisor humano la
   audita, **Then** el resultado queda registrado en `REVISION.md` con las
   decisiones de alcance, los defectos encontrados y las mutaciones de
   regresión (SK-04).

---

### User Story 2 - Skill `seg-code-audit`: auditoría de seguridad del código IA (Priority: P1)

Como auditor del equipo quiero una Skill determinista que audite la seguridad
del código generado por IA — la batería negativa del spec 009, la auditoría de
dependencias anti-alucinación/CVEs y un chequeo de secretos en código y logs —
para que un regreso de seguridad bloquee la integración igual que un fallo
funcional.

**Why this priority**: es la Skill de "auditoría de seguridad en código
generado" que exige el curso; orquesta en un solo comando lo que hoy está
disperso en tres verificadores.

**Independent Test**: se puede probar ejecutando la Skill con un solo comando
y verificando que (a) ejecuta las tres verificaciones con veredicto
Pass/Fail cada una, (b) funciona sin red (snapshot de dependencias), (c)
detecta un secreto inyectado en un archivo versionado (mutación de regresión)
y (d) deja evidencia reproducible en `evidence/e3/`.

**Requisitos e invariantes**: SK-05, SK-06, SK-07, SK-08; hereda SEG-04,
SEG-10, SEG-11, E2-05.

**Acceptance Scenarios**:

1. **Given** el repositorio, **When** el auditor ejecuta `seg-code-audit` con
   un solo comando, **Then** la Skill ejecuta las tres verificaciones — batería
   `tests/security` (marcador `seg`), auditoría de dependencias y barrido de
   secretos — reutilizando los verificadores existentes y emitiendo un
   veredicto Pass/Fail por verificación (SK-05).
2. **Given** un entorno sin red, **When** se ejecuta la Skill, **Then** la
   auditoría de dependencias usa el snapshot versionado con fecha de corte y
   la Skill termina determinista; lo no medido se declara "no medido" con su
   razón, nunca Pass por omisión (SK-05, SEG-10).
3. **Given** un secreto real (token, contraseña) versionado en el árbol del
   repositorio, o un `.env` versionado, **When** corre el barrido de secretos,
   **Then** el veredicto es Fail con archivo y línea (SK-05).
4. **Given** un regreso de seguridad (prueba negativa roja, CVE, secreto),
   **When** la Skill termina, **Then** el exit code es 1 y la integración se
   bloquea (SK-06).
5. **Given** la corrida de la Skill, **When** termina, **Then** deja evidencia
   en `evidence/e3/` con fecha, comando y salida (SK-07, E2-05).
6. **Given** la primera versión de la Skill, **When** el revisor humano la
   audita, **Then** el resultado queda registrado en `REVISION.md` (SK-08).

---

### User Story 3 - Informe de revisión humana con ejemplos reales (Priority: P1)

Como equipo queremos un informe de revisión humana que documente con ejemplos
reales qué defectos ocultos, falsos positivos o brechas de seguridad generó la
IA durante el Entregable 3 y cómo intervino el equipo, para demostrar el
control humano sobre la generación asistida (insumo directo de la sección 5
del informe final del curso).

**Why this priority**: es el segundo entregable literal del punto 4; sin
ejemplos reales y verificables, la revisión humana sería una afirmación vacía.

**Independent Test**: se puede probar verificando que el informe existe
versionado, que cada defecto citado tiene su fuente real (bitácora PL-15/PL-16,
evidencia `evidence/e3/` o código) y que la tabla defecto → detección →
corrección → evidencia es completa y trazable.

**Requisitos e invariantes**: SK-09, SK-10; hereda E2-01 (revisión humana con
evidencia), SEG-09 (registro de defectos de seguridad de la IA).

**Acceptance Scenarios**:

1. **Given** los defectos, falsos positivos y brechas que la IA generó durante
   el Entregable 3, **When** el equipo consulta el informe, **Then** cada uno
   aparece con: qué fue, dónde se detectó, quién/cómo se corrigió y la
   evidencia que lo respalda (SK-09).
2. **Given** una afirmación del informe, **When** se verifica, **Then** remite
   a una fuente real del repositorio: entrada PL-15/PL-16 de la bitácora,
   archivo de `evidence/e3/`, comentario de código o commit; nada se inventa
   (SK-09).
3. **Given** el informe, **When** el equipo redacta la sección 5 del informe
   final del curso, **Then** puede derivarla directamente del informe de
   revisión humana sin re-investigar (SK-10).

---

### User Story 4 - Integración al grader determinista y al flujo de commit (Priority: P2)

Como equipo quiero que las dos Skills nuevas corran como verificaciones más del
grader determinista del spec 008 a nivel de repositorio, para que un regreso
de calidad de pruebas o de seguridad haga fallar el veredicto REPO y bloquee
la integración igual que cualquier otro fallo.

**Why this priority**: sin integración al pipeline, las Skills serían un
ejercicio manual; el grader es el veredicto de integración (EV-12).

**Independent Test**: se puede probar ejecutando
`evals/graders/grader_determinista.py --repo` y verificando que incluye las
dos verificaciones nuevas con veredicto Pass, y que una mutación que rompa lo
que vigilan (prueba engañosa o secreto versionado) hace fallar el veredicto.

**Requisitos e invariantes**: SK-11, SK-12; hereda EV-07, EV-11, EV-12, SEG-11,
SEG-12.

**Acceptance Scenarios**:

1. **Given** el grader determinista del spec 008, **When** se ejecuta a nivel
   de repositorio, **Then** incluye una verificación por Skill nueva
   (invocando su script con el intérprete actual), con veredicto Pass/Fail y
   salida adjunta, sin duplicar verificadores existentes (SK-11).
2. **Given** un regreso detectable por una Skill (prueba engañosa en `tests/`,
   prueba sin trazabilidad, prueba negativa roja, CVE, secreto versionado),
   **When** corre el grader, **Then** el veredicto REPO es Fail y la
   integración se bloquea (SK-12, EV-12).
3. **Given** un entorno sin claves de proveedor externo, **When** corre el
   grader con las Skills nuevas, **Then** todo es reproducible con un solo
   comando en modo determinista (SK-11, EV-11).

---

### Edge Cases

- Prueba con `pytest.raises` como única aserción: es una aserción legítima
  (el detector ya lo trata así desde la corrección del falso positivo de
  PL-15); la Skill no la marca como engañosa (SK-01).
- Helper privado `_x` sin docstring: no es una prueba; la Skill solo evalúa
  funciones `test_*` y no exige docstrings a helpers (falso positivo corregido
  en PL-15, SK-01).
- Archivo de `tests/` que no se puede analizar (error de sintaxis): la
  dimensión correspondiente es `error`, nunca Pass por omisión (SK-02, EV-07).
- Fixture declarado con un token de ejemplo (placeholder de `.env.example`):
  el barrido de secretos excluye los placeholders documentados y los fixtures
  de ataque declarados; un hallazgo real no se puede excluir por conveniencia
  (SK-05).
- Auditoría de dependencias sin red y sin snapshot: la verificación declara
  "no medido" con su razón y el veredicto es Fail, nunca Pass (SK-05, SEG-10).
- Skill invocada sobre una ruta inexistente: exit 2 con mensaje explícito
  (SK-02, SK-06).
- La Skill `test-quality-guard` sobre artefactos del Golden Dataset
  (`evals/golden/**/artefactos/`): los evalúa igual; T-CTRL-02 (control
  engañoso deliberado) debe ser detectado (SK-01).
- Las dimensiones `calidad_codigo` y `legibilidad` de la rúbrica: la Skill no
  las emite; siguen siendo del LLM-as-a-Judge (EV-08) — la Skill determinista
  no finge juicio subjetivo (SK-01).

## Requirements *(mandatory)*

### Functional Requirements

Los requisitos de esta especificación se numeran `SK-xx` (Skills y revisión
humana del proceso). No son requisitos de producto: no se agregan a
`docs/specs/sdd/requirements.yaml` ni modifican agregados, invariantes o la
RTM del dominio.

- **SK-01** — La Skill `test-quality-guard` MUST estar versionada en
  `skills/test-quality-guard/` con `SKILL.md` (frontmatter `name`/`description`,
  cuándo usar, entrada, reglas, uso con comando ejecutable, salida, límites,
  evidencia) y un script determinista sin IA ni red que evalúe el árbol de
  pruebas en tres dimensiones — `pruebas_enganosas` (reutilizando
  `evals/graders/heuristica_pruebas.py`), `trazabilidad_requisitos`
  (`rf()/nfr()/seg()` con la misma semántica de `bdd-pytest-sync`) y
  `casos_borde` (heurística determinista documentada) — emitiendo un veredicto
  Pass/Fail por dimensión y mapeando sus hallazgos a la escala 1-5 de
  `evals/graders/rubrica.yaml` solo en las dimensiones `pruebas_enganosas` y
  `cobertura_casos_borde`; las dimensiones de código quedan para el
  LLM-as-a-Judge.
- **SK-02** — La Skill `test-quality-guard` MUST ser invocable con un solo
  comando documentado, aceptar una ruta (por defecto `tests/`) y producir
  salida legible y `--json`; exit 0 solo si todas las dimensiones pasan, 1 si
  alguna falla, 2 si no puede ejecutarse; un archivo no analizable produce
  `error`, nunca Pass por omisión.
- **SK-03** — Toda corrida oficial de `test-quality-guard` MUST dejar evidencia
  en `evidence/e3/` con fecha, comando y salida (hereda E2-05).
- **SK-04** — La Skill `test-quality-guard` MUST incluir `REVISION.md` con la
  revisión humana registrada: decisiones de alcance, defectos de la primera
  versión, verificación sobre el repo real y mutaciones de regresión (una
  prueba engañosa inyectada y una sin trazabilidad inyectada deben hacerla
  fallar).
- **SK-05** — La Skill `seg-code-audit` MUST estar versionada en
  `skills/seg-code-audit/` con `SKILL.md` y un script determinista sin IA que
  orqueste tres verificaciones reutilizando las existentes — batería
  `tests/security` (marcador `seg`), auditoría de dependencias
  (`scripts/auditar_dependencias.py`, offline por defecto con snapshot y
  `--online` opcional) y barrido de secretos del árbol versionado (regex de
  tokens/keys, `.env` no versionado, `.env.example` solo placeholders) — con
  veredicto Pass/Fail por verificación; lo no medido se declara "no medido"
  con su razón.
- **SK-06** — La Skill `seg-code-audit` MUST ser invocable con un solo comando
  documentado, producir salida legible y `--json`, y usar los códigos de
  salida 0/1/2 con la misma política de nunca-Pass-por-omisión; un regreso de
  seguridad (prueba negativa roja, CVE, secreto versionado) MUST producir
  exit 1.
- **SK-07** — Toda corrida oficial de `seg-code-audit` MUST dejar evidencia en
  `evidence/e3/` con fecha, comando y salida (hereda E2-05).
- **SK-08** — La Skill `seg-code-audit` MUST incluir `REVISION.md` con la
  revisión humana registrada y al menos una mutación de regresión (un secreto
  inyectado en un archivo versionado debe hacerla fallar).
- **SK-09** — El informe de revisión humana MUST estar versionado en
  `docs/e3/informe-revision-humana.md` y documentar, con ejemplos reales ya
  registrados en las bitácoras PL-15/PL-16 y en `evidence/e3/`, los defectos
  ocultos, falsos positivos y brechas de seguridad que generó la IA durante el
  Entregable 3, en una tabla defecto → dónde se detectó → quién/cómo se
  corrigió → evidencia; cada afirmación MUST remitir a una fuente real del
  repositorio, sin ejemplos inventados.
- **SK-10** — El informe de revisión humana MUST ser suficiente para derivar la
  sección "Construcción asistida por IA y revisión humana" del informe técnico
  consolidado del punto 5 sin re-investigar.
- **SK-11** — Ambas Skills MUST integrarse al grader determinista del spec 008
  (`evals/graders/grader_determinista.py::verificar_repo`) como verificaciones
  nuevas del repo, invocando sus scripts sin duplicar verificadores
  existentes, y MUST ser reproducibles con un solo comando y sin claves de
  proveedor externo.
- **SK-12** — Un regreso detectable por cualquiera de las dos Skills MUST
  hacer fallar el veredicto REPO del grader y bloquear la integración (hereda
  EV-12, SEG-12).

### Key Entities

Entidades nuevas del proceso de control sobre la IA; no pertenecen al modelo
de dominio del producto y no se agregan a `docs/specs/sdd/domain-model.yaml`.

- **SkillVerificacion**: verificador determinista versionado en `skills/`;
  atributos: nombre, comando ejecutable, entrada, reglas/verificaciones,
  códigos de salida, evidencia que produce y registro de revisión humana.
- **DimensionCalidad** (test-quality-guard): eje de evaluación de pruebas —
  `pruebas_enganosas`, `trazabilidad_requisitos`, `casos_borde` — con
  veredicto Pass/Fail y, donde aplica, calificación 1-5 mapeada desde
  `Rubrica`.
- **HallazgoSegreto** (seg-code-audit): secreto o patrón sensible detectado en
  el árbol versionado; atributos: archivo, línea, tipo de patrón y severidad.
- **InformeRevisionHumana**: consolidado de los defectos ocultos, falsos
  positivos y brechas de seguridad generados por la IA durante el Entregable
  3; atributos: defecto, dónde se detectó, corrección aplicada y evidencia.
- **RegistroRevisionSkill** (`REVISION.md`): revisión humana de la primera
  versión de una Skill: decisiones de alcance, defectos, verificación sobre el
  repo real y mutaciones de regresión.

## Success Criteria *(mandatory)*

### Measurable Outcomes

| Criterio verificable | Requisito | Verificación |
| :--- | :--- | :--- |
| Skill `test-quality-guard` versionada, determinista, con veredicto por dimensión y mapeo a la rúbrica. | SK-01, SK-02 | Corrida sobre `tests/` y sobre T-CTRL-02; salida legible y `--json`. |
| Mutaciones de regresión de `test-quality-guard`: prueba engañosa y prueba sin trazabilidad inyectadas → Fail. | SK-04 | Corrida sobre copia mutada; `REVISION.md` con salidas reales. |
| Skill `seg-code-audit` versionada, determinista, con tres verificaciones reutilizadas y veredicto por verificación. | SK-05, SK-06 | Corrida offline; salida legible y `--json`. |
| Mutación de regresión de `seg-code-audit`: secreto inyectado → Fail. | SK-08 | Corrida sobre copia mutada; `REVISION.md` con salida real. |
| Evidencia de ambas corridas oficiales en `evidence/e3/` con fecha, comando y salida. | SK-03, SK-07 | Archivos versionados (regla E2-05). |
| Informe de revisión humana con ejemplos reales y tabla defecto→detección→corrección→evidencia. | SK-09, SK-10 | Contraste de cada afirmación contra PL-15/PL-16/evidencia. |
| Grader `--repo` con las dos verificaciones nuevas en Pass; regreso → Fail. | SK-11, SK-12 | `grader_determinista.py --repo`; mutación de control. |

## Fuera de alcance

- Informe técnico consolidado, rama `entregable-3` final y tag `v1.0.0` del
  punto 5 (siguiente capa de cierre).
- Modificar las cuatro Skills existentes (`rtm-audit`, `ddd-bdd-impact`,
  `arch-guard`, `bdd-pytest-sync`) salvo la integración mínima del grader.
- Sustituir al LLM-as-a-Judge: las dimensiones subjetivas de la rúbrica
  (`calidad_codigo`, `legibilidad`) siguen siendo del juez (EV-08).
- Pentesting externo, fuzzing continuo o análisis dinámico: la Skill de
  seguridad orquesta verificadores estáticos y de batería ya existentes.
- Re-auditar el código del Entregable 2: las Skills vigilan el árbol actual y
  los artefactos nuevos que genere la IA.

## Assumptions

- Las dos Skills propuestas por el equipo son `test-quality-guard` y
  `seg-code-audit`, ambas distintas de las cuatro de E1/E2 y reutilizadoras de
  la infraestructura de los specs 008/009 (detector, rúbrica, marcadores,
  batería, auditoría de dependencias).
- La dimensión `casos_borde` de `test-quality-guard` usa heurísticas
  deterministas documentadas (pruebas negativas con `pytest.raises`,
  parametrizaciones de límites exactos); lo que la heurística no puede medir
  se declara, no se inventa.
- El barrido de secretos de `seg-code-audit` comparte reglas con la prueba
  `test_seg_v3_secretos.py` (regresión existente); la relación y las
  exclusiones legítimas (placeholders, fixtures de ataque declarados) quedan
  documentadas en el contrato de la Skill y en `REVISION.md`.
- La evidencia de las corridas oficiales se archiva en `evidence/e3/`
  (`test-quality-guard.md` y `seg-code-audit.md`) y la bitácora registra la
  sesión como PL-17.
- El informe de revisión humana usa exclusivamente materiales reales ya
  documentados: mypy 19→45 errores, falsos positivos del detector y del juez
  (T-cb-05), `-k diez_mb` exit 5, sobrescritura de `evidence/e2/load-nfr01.json`,
  shellHook del flake, y las brechas H-1/H-2 + CVE de PL-16.
