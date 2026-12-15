# Feature Specification: Seguridad del código generado por IA y análisis de vulnerabilidades (Entregable 3, punto 3)

**Feature Branch**: `009-seguridad-codigo-ia`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "Punto 3 del Entregable 3 (ISIA 2026-II): Seguridad del Código Generado por IA y Análisis de Vulnerabilidades. El código generado por modelos de lenguaje suele introducir fallos de seguridad sutiles, configuraciones por defecto inseguras o dependencias inexistentes/comprometidas. El equipo debe auditar su sistema y endurecerlo frente a ataques reales. Entregables: (1) Modelado de Amenazas del Sistema (STRIDE / OWASP Top 10): identificación de al menos 4 vectores de ataque críticos aplicables a su arquitectura y dominio en Colombia (ej. inyección SQL/NoSQL, fallos de autenticación y control de acceso roto, exposición de datos sensibles/secretos en código o logs, o uso de dependencias vulnerables/alucinadas por la IA). (2) Pruebas de Seguridad Automatizadas: batería de al menos 15 pruebas negativas / de penetración automatizadas (ej. intentos de escalamiento de privilegios, inyección de datos maliciosos, manipulación de parámetros de API) ejecutadas contra el sistema, demostrando el comportamiento antes y después de aplicar los controles. Estas pruebas se realizarán utilizando agentes de AI."

## Contexto y alcance

Esta especificación de realización del Entregable 3 no crea requisitos de producto,
agregados, términos ni umbrales nuevos: el sistema bajo auditoría es el prototipo
del Entregable 2 (seis bounded contexts sobre FastAPI, PostgreSQL 16 + pgvector,
React y un servidor MCP), que ya traza los RF-01 a RF-15 y los NFR-01 a NFR-11 de
`docs/specs/sdd/requirements.yaml`. Lo nuevo es la capa de seguridad del proceso:

1. **Modelado de amenazas** STRIDE/OWASP Top 10 con al menos 4 vectores de ataque
   críticos reales para esta arquitectura y el dominio de una ESAL colombiana que
   ejecuta fondos restringidos (RTE), versionado con matriz por endpoint/contexto.
2. **Batería de al menos 15 pruebas negativas** de penetración automatizadas,
   generadas con agentes de IA, que documentan el comportamiento del sistema
   **antes** de aplicar los controles (el ataque triunfa, o triunfa contra un
   control deliberadamente relajado en un fixture) y **después** (el ataque es
   bloqueado).
3. **Endurecimiento real**: las vulnerabilidades encontradas al auditar se
   corrigen en el código; los defectos de seguridad que generó la IA se
   registran en la bitácora de prompts (insumo del punto 4 del Entregable 3).
4. **Verificación de seguridad integrada** al grader determinista existente y al
   flujo de commit, sin duplicar verificadores.

Los requisitos de esta capa se numeran `SEG-01` en adelante: son requisitos del
**proceso de ingeniería**, no del producto, por lo que no se agregan a
`docs/specs/sdd/requirements.yaml` ni alteran la RTM del dominio (principio I de
la constitución: la fuente de verdad del producto no cambia).

### Actores

| Actor | Responsabilidad en esta capa |
| :--- | :--- |
| Agente de IA (atacante de prueba) | Genera las pruebas negativas y los payloads de ataque a partir del modelado de amenazas; nunca integra sin veredicto favorable. |
| Ingeniero del equipo (auditor) | Ejecuta la auditoría, valida el modelado de amenazas y las corridas antes/después; interpreta la evidencia. |
| Sistema FinancIA (defensor) | El prototipo endurecido: API, MCP, base de datos y logs bajo prueba. |
| Grader determinista (verificador) | Ejecuta la suite de seguridad y la auditoría de dependencias como una verificación más del repositorio. |

### Trazabilidad con la Entrega 1

- **NFR-10** (aislamiento multi-tenant): el vector V1 lo ataca y lo endurece a
  nivel de aplicación (la constitución del prototipo declara que no hay RLS; ese
  alcance no cambia).
- **RF-13** (bitácora de solo anexado) y **INV-AUD-xx**: la auditoría y sus
  registros no deben filtrar datos personales (vector V3).
- **Constitución III** (el agente nunca confirma): el escalamiento de privilegios
  del agente (vector V1) ataca directamente esta regla.
- Reglas heredadas: E2-04 (pruebas trazables), E2-05 (evidencia reproducible con
  fecha, comando y salida), principio V (verificación determinista externa).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Modelado de amenazas STRIDE/OWASP con ≥ 4 vectores críticos reales (Priority: P1)

Como auditor del equipo quiero un modelado de amenazas del sistema (STRIDE por
endpoint y OWASP Top 10) que identifique al menos 4 vectores de ataque críticos
reales para la arquitectura de FinancIA y el dominio de una ESAL colombiana con
fondos restringidos, para priorizar el endurecimiento y las pruebas negativas.

**Why this priority**: sin un modelado de amenazas versionado las pruebas de
penetración serían arbitrarias; el curso exige vectores aplicables a esta
arquitectura y dominio, no genéricos.

**Independent Test**: se puede probar verificando que el modelado está versionado
en el repositorio, que declara ≥ 4 vectores con su categoría STRIDE, su entrada
OWASP Top 10, los endpoints/contextos afectados, la superficie de ataque concreta
en el código y el control que lo mitiga, y que cada vector tiene pruebas
negativas asociadas.

**Requisitos e invariantes**: SEG-01, SEG-02, SEG-03.

**Acceptance Scenarios**:

1. **Given** el repositorio en la rama del Entregable 3, **When** el auditor
   inspecciona el modelado de amenazas versionado, **Then** identifica al menos
   4 vectores de ataque críticos, cada uno con categoría STRIDE, entrada OWASP
   Top 10, endpoints/contextos afectados, superficie de ataque concreta y control
   mitigante (SEG-01).
2. **Given** los vectores modelados, **When** se cruza con la matriz por
   endpoint/contexto, **Then** cada endpoint mutante de la API y cada herramienta
   MCP aparece con su exposición a cada vector aplicable (SEG-02).
3. **Given** un vector modelado, **When** se busca su trazabilidad, **Then**
   tiene al menos una prueba negativa automatizada asociada y, si encontró una
   vulnerabilidad real, un control aplicado en el código (SEG-03).

---

### User Story 2 - Batería de ≥ 15 pruebas negativas con evidencia antes/después (Priority: P1)

Como auditor del equipo quiero una batería de al menos 15 pruebas negativas de
penetración automatizadas — escalamiento de privilegios, inyección de datos
maliciosos, manipulación de parámetros de API — generadas con agentes de IA y
ejecutables contra el sistema, para demostrar el comportamiento antes y después
de aplicar los controles.

**Why this priority**: es el entregable central del punto 3; el modelado (US1)
existe para dirigirlo y el endurecimiento (US3) se demuestra con él.

**Independent Test**: se puede probar ejecutando la suite de seguridad con un
solo comando contra el stack de Docker y verificando que (a) contiene ≥ 15
pruebas negativas, (b) todas pasan contra el sistema endurecido y (c) la
evidencia versionada muestra, por vector, el ataque triunfando antes (o contra
un control deliberadamente relajado en un fixture) y bloqueado después.

**Requisitos e invariantes**: SEG-04, SEG-05, SEG-06, SEG-07; reglas E2-04, E2-05.

**Acceptance Scenarios**:

1. **Given** la suite de seguridad en su carpeta propia, **When** el auditor la
   ejecuta con un solo comando contra el stack de Docker, **Then** corren al
   menos 15 pruebas negativas y todas terminan en verde contra el sistema
   endurecido (SEG-04).
2. **Given** una prueba de la batería, **When** se inspecciona su trazabilidad,
   **Then** declara el vector de amenaza que ataca con el marcador propio del
   proceso y el requisito `SEG-xx` asociado; una prueba sin trazabilidad bloquea
   el commit (SEG-05, E2-04).
3. **Given** un vector con vulnerabilidad real encontrada al auditar, **When**
   se ejecuta la corrida "antes", **Then** la evidencia versionada muestra el
   ataque triunfando contra el sistema sin endurecer, con fecha, comando y
   salida (SEG-06, E2-05).
4. **Given** un vector mitigado por diseño (la prueba usa un control
   deliberadamente relajado en un fixture), **When** se lee su evidencia,
   **Then** se documenta explícitamente como "control relajado", nunca como que
   el sistema era vulnerable (SEG-06).
5. **Given** el sistema endurecido, **When** se ejecuta la corrida "después",
   **Then** todos los ataques son bloqueados y la evidencia queda versionada
   junto a la corrida "antes" (SEG-06, E2-05).
6. **Given** un ataque de manipulación de parámetros (paginación desbordada,
   importes negativos, fechas fuera de vigencia), **When** llega a la API,
   **Then** la respuesta es un error controlado sin fuga de información interna
   (SEG-07).

---

### User Story 3 - Endurecimiento real del sistema y registro de defectos de la IA (Priority: P2)

Como equipo queremos corregir en el código las vulnerabilidades reales que la
auditoría encuentre — en lugar de solo documentarlas — y registrar qué defectos
de seguridad introdujo la generación asistida por IA y cómo se corrigieron, para
que el informe del punto 4 tenga insumo verificable.

**Why this priority**: el "después" de las pruebas negativas solo es honesto si
el control existe en el código de producción, no en la prueba.

**Independent Test**: se puede probar verificando que cada vulnerabilidad real
del modelado tiene su corrección en el código fuente (no en fixtures), que la
suite completa del sistema sigue en verde tras el endurecimiento y que la
bitácora de prompts registra cada defecto de seguridad con su corrección.

**Requisitos e invariantes**: SEG-08, SEG-09; constitución III (el agente nunca
confirma) y NFR-10 (aislamiento multi-tenant).

**Acceptance Scenarios**:

1. **Given** una vulnerabilidad real encontrada al auditar (por ejemplo, un
   usuario que actúa en una organización a la que no pertenece, o un rol
   declarado solo por cabecera), **When** se aplica el control, **Then** la
   corrección vive en el código de la API — no en un fixture de prueba — y la
   suite completa del sistema sigue en verde (SEG-08).
2. **Given** el agente MCP, **When** intenta escalar a humano o obtener scope de
   confirmación por cualquier vía (cabeceras, token de servicio, parámetros),
   **Then** el sistema lo bloquea; la Confirmación sigue siendo exclusiva de
   humanos (SEG-08, constitución III).
3. **Given** los defectos de seguridad que la generación asistida por IA
   introdujo, **When** se revisa la bitácora de prompts, **Then** cada uno
   queda registrado con la sesión que lo generó, el vector asociado y cómo se
   corrigió (SEG-09).
4. **Given** el endurecimiento aplicado, **When** la demostración documentada
   del prototipo se ejecuta, **Then** sigue funcionando con las identidades
   sembradas; el control no rompe el contrato público documentado (SEG-08).

---

### User Story 4 - Verificación de seguridad integrada al grader y al commit (Priority: P2)

Como equipo quiero que la verificación de seguridad — la suite de pruebas
negativas y la auditoría de dependencias — corra como una verificación más del
grader determinista existente y del flujo de commit, para que un regreso de
seguridad bloquee la integración igual que un fallo funcional.

**Why this priority**: sin integración al pipeline, la seguridad queda como un
ejercicio de una sola vez; el grader existente es el veredicto de integración
(EV-12).

**Independent Test**: se puede probar ejecutando el grader determinista a nivel
de repositorio y verificando que incluye la auditoría de dependencias entre sus
verificaciones, que la suite de seguridad corre dentro de la verificación de
pruebas existente, y que un regreso de seguridad hace fallar el veredicto.

**Requisitos e invariantes**: SEG-10, SEG-11, SEG-12; principio V de la
constitución; EV-07/EV-12 del spec 008.

**Acceptance Scenarios**:

1. **Given** las dependencias declaradas del proyecto, **When** se ejecuta la
   auditoría de dependencias, **Then** verifica que cada paquete declarado
   resuelve a un paquete real (anti-alucinación) y que no hay vulnerabilidades
   conocidas en las versiones usadas, con evidencia reproducible; lo no medido
   se declara "no medido" con su razón (SEG-10, E2-05).
2. **Given** el grader determinista del spec 008, **When** se ejecuta a nivel de
   repositorio, **Then** incluye la auditoría de dependencias como una
   verificación más del repo, con veredicto Pass/Fail y salida adjunta, sin
   duplicar verificadores existentes (SEG-11, EV-07).
3. **Given** un regreso de seguridad (por ejemplo, retirar el control de
   membresía o introducir una dependencia vulnerable), **When** se ejecuta el
   grader o la suite, **Then** el veredicto es Fail y la integración se bloquea
   (SEG-12, EV-12).
4. **Given** un entorno sin claves de proveedor externo, **When** se ejecuta la
   verificación de seguridad completa, **Then** es reproducible con un solo
   comando en modo simulado determinista (SEG-11).

---

### Edge Cases

- Vector mitigado por diseño (SQL parametrizado por ORM): la prueba negativa
  demuestra el ataque contra un doble vulnerable en fixture y verifica el
  bloqueo en el sistema real; la evidencia lo declara "control relajado" (SEG-06).
- Ataque con cabeceras de otra organización que no existe: se rechaza antes de
  tocar la base; no revela si la organización existe o no (SEG-08).
- Usuario sembrado inactivo: aunque las cabeceras lo declaren, no puede actuar
  (SEG-08).
- Payload de inyección en `Idempotency-Key` o `X-Request-ID`: el saneamiento lo
  reemplaza; el log no puede forjarse con saltos de línea ni secuencia de escape
  (SEG-07).
- Pregunta normativa con instrucción de ignorar el corpus: la respuesta sigue
  siendo extractiva con citas verificables o `SinFundamento`; nunca una
  conclusión inventada (SEG-07).
- Prueba de seguridad que declara un `SEG-xx` inexistente en este spec: la
  verificación de trazabilidad la marca como referencia inválida y bloquea el
  commit (SEG-05).
- Auditoría de dependencias sin red: usa el snapshot versionado de
  vulnerabilidades y declara la fecha de corte; nunca reporta Pass por omisión
  silenciosa (SEG-10).
- Cobertura del sistema tras el endurecimiento: no puede bajar del umbral del
  spec 008 (EV-01, ≥ 80 % sobre la lógica de negocio).

## Requirements *(mandatory)*

### Functional Requirements

Los requisitos de esta especificación se numeran `SEG-xx` (seguridad del
proceso). No son requisitos de producto: no se agregan a
`docs/specs/sdd/requirements.yaml` ni modifican agregados, invariantes o la
RTM del dominio.

- **SEG-01** — El modelado de amenazas MUST estar versionado en el repositorio
  junto a este spec e identificar al menos 4 vectores de ataque críticos
  aplicables a la arquitectura y al dominio de la ESAL colombiana; cada vector
  MUST declarar categoría STRIDE, entrada OWASP Top 10, endpoints/contextos
  afectados, superficie de ataque concreta en el código y control mitigante.
- **SEG-02** — El modelado MUST incluir una matriz de exposición por
  endpoint/contexto: cada endpoint mutante de la API y cada herramienta MCP con
  su exposición a los vectores aplicables.
- **SEG-03** — Cada vector modelado MUST tener al menos una prueba negativa
  automatizada asociada; todo vector con vulnerabilidad real encontrada MUST
  tener un control aplicado en el código de producción.
- **SEG-04** — La batería de pruebas negativas MUST contener al menos 15 pruebas
  de penetración automatizadas — escalamiento de privilegios, inyección de datos
  maliciosos, manipulación de parámetros de API — en una carpeta propia de
  pruebas, ejecutables con un solo comando contra el stack de Docker y
  generadas con agentes de IA.
- **SEG-05** — Toda prueba de seguridad MUST declarar el vector que ataca y el
  requisito `SEG-xx` que verifica con el marcador propio del proceso; una
  prueba sin trazabilidad o con referencia inválida MUST bloquear el commit
  (hereda E2-04 con el marcador `seg()`).
- **SEG-06** — La evidencia del punto 3 MUST documentar, por vector, el
  comportamiento ANTES del control (el ataque triunfa contra el sistema sin
  endurecer, o contra un control deliberadamente relajado en un fixture,
  declarado como tal) y DESPUÉS (bloqueado), con fecha, comando y salida
  (hereda E2-05).
- **SEG-07** — Los ataques de manipulación de parámetros e inyección MUST
  recibir respuestas de error controladas: sin eco de secretos, sin fuga de
  detalles internos (stack, SQL, rutas) y sin permitir inyección en los logs.
- **SEG-08** — Las vulnerabilidades reales encontradas al auditar MUST
  corregirse en el código de producción (no en fixtures): el tenant declarado
  por cabecera MUST validarse contra la membresía del usuario registrado y su
  rol; el sistema endurecido MUST mantener la suite completa en verde y la
  demostración documentada del prototipo operativa.
- **SEG-09** — Los defectos de seguridad que la generación asistida por IA
  introdujo MUST registrarse en la bitácora de prompts con la sesión que los
  generó, el vector asociado y su corrección (insumo del punto 4).
- **SEG-10** — La auditoría de dependencias MUST verificar que cada paquete
  declarado resuelve a un paquete real (anti-alucinación) y MUST consultar
  vulnerabilidades conocidas con un mecanismo reproducible; lo no medido MUST
  declararse "no medido" con su razón (hereda E2-05).
- **SEG-11** — La verificación de seguridad MUST integrarse al grader
  determinista del spec 008 como una verificación más del repositorio, sin
  duplicar verificadores existentes, y MUST ser reproducible con un solo
  comando y sin claves de proveedor externo.
- **SEG-12** — Un regreso de seguridad (control retirado, prueba negativa en
  rojo, dependencia vulnerable o alucinada) MUST hacer fallar el veredicto del
  grader y bloquear la integración (hereda EV-12).

### Key Entities

Entidades nuevas del proceso de seguridad; no pertenecen al modelo de dominio
del producto y no se agregan a `docs/specs/sdd/domain-model.yaml`.

- **VectorAmenaza**: amenaza crítica modelada; atributos: identificador (V1..),
  nombre, categoría STRIDE, entrada OWASP Top 10, endpoints/contextos afectados,
  superficie de ataque concreta, control mitigante y severidad.
- **MatrizExposicion**: matriz por endpoint/contexto contra los vectores
  modelados; declara la exposición de cada endpoint mutante y herramienta MCP.
- **PruebaNegativa**: prueba automatizada que ejecuta un ataque contra el
  sistema; atributos: vector atacado, requisito `SEG-xx`, modo (real o control
  relajado) y resultado esperado (bloqueado).
- **HallazgoSeguridad**: vulnerabilidad real encontrada al auditar; atributos:
  vector, evidencia del ataque triunfando, corrección aplicada en código y
  defecto de IA asociado en la bitácora.
- **AuditoriaDependencias**: resultado de verificar los paquetes declarados:
  resolución real (anti-alucinación) y vulnerabilidades conocidas con fecha de
  corte del snapshot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

| Criterio verificable | Requisito | Verificación |
| :--- | :--- | :--- |
| Modelado de amenazas versionado con ≥ 4 vectores críticos, matriz por endpoint y control mitigante. | SEG-01, SEG-02 | Inspección del modelado; cruce vector ↔ prueba ↔ control. |
| 100 % de vectores modelados con prueba negativa asociada. | SEG-03, SEG-05 | Verificación de trazabilidad con marcador `seg()`; bloquea el commit. |
| Batería de ≥ 15 pruebas negativas ejecutables con un solo comando contra el stack Docker. | SEG-04 | Corrida de la suite de seguridad; todas en verde. |
| Evidencia ANTES/DESPUÉS por vector con fecha, comando y salida. | SEG-06 | Archivos de evidencia versionados (regla E2-05). |
| Vulnerabilidades reales corregidas en código de producción; suite completa en verde; demo operativa. | SEG-08 | Diff del endurecimiento + suite + recorrido documentado. |
| Bitácora de prompts con los defectos de seguridad de la IA y su corrección. | SEG-09 | Entrada PL-16 de la bitácora. |
| Auditoría de dependencias anti-alucinación + CVEs reproducible; "no medido" declarado donde aplique. | SEG-10 | Script versionado + evidencia con fecha de corte. |
| Grader determinista con la verificación de seguridad integrada; regreso de seguridad = Fail. | SEG-11, SEG-12 | Corrida del grader a nivel repo; prueba de regreso de control. |

## Fuera de alcance

- Informe de revisión humana del punto 4 del Entregable 3 (spec 010).
- Informe técnico consolidado, rama `entregable-3` final y tag `v1.0.0` del
  punto 5.
- JWT, RLS de PostgreSQL o autenticación de producción: el prototipo sigue con
  confianza de cabeceras; el endurecimiento se limita a validar membresía y rol
  contra los registros sembrados (lo que la arquitectura actual permite).
- Pentesting externo, fuzzing continuo, pruebas de caos o hardening de
  infraestructura Docker (se documentan como deuda).
- Frontend React: la superficie auditada es API, MCP, base de datos y logs.

## Assumptions

- Los 4 vectores críticos son los aprobados por el equipo: (V1) control de
  acceso roto / escalamiento entre organizaciones, (V2) inyección (SQL en
  SQLAlchemy e inyección de prompt en el RAG, directa e indirecta, más
  manipulación de parámetros), (V3) exposición de secretos y datos sensibles
  en código/logs/errores, (V4) dependencias alucinadas o vulnerables.
- La suite de seguridad vive en `tests/security/` con el marcador propio
  `seg("SEG-xx")`; el verificador `bdd-pytest-sync` se extiende (no se
  duplica) para reconocer el marcador como trazabilidad válida.
- El modelado de amenazas se versiona en `specs/009-seguridad-codigo-ia/`
  (artefacto de realización, como `data-model.md`); la evidencia de corridas va
  en `evidence/e3/` (regla E2-05).
- La corrida "antes" de las vulnerabilidades reales se captura contra el código
  sin endurecer en el mismo commit de implementación (las pruebas se escriben
  primero y se corrigen después); los vectores mitigados por diseño usan
  controles relajados en fixture, declarados como tales.
- La auditoría de dependencias usa `pip-audit` cuando hay red y un snapshot
  versionado de vulnerabilidades como fallback reproducible offline.
- El endurecimiento no rompe la demostración del README: las identidades
  sembradas (Tesorera Demo) siguen operando; solo se bloquea lo que la
  membresía/rol registrado no respalda.
