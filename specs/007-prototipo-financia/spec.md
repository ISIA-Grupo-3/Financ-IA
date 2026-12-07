# Feature Specification: Prototipo funcional de FinancIA (Entregable 2)

**Feature Branch**: `007-prototipo-financia`

**Created**: 2026-12-06

**Status**: Draft

**Input**: User description: "Prototipo funcional operativo de FinancIA, el copiloto de trazabilidad de fondos para ESAL colombianas ya especificado en el Entregable 1. Esta especificación de realización no crea requisitos nuevos: implementa y traza los RF-01 a RF-15 y los NFR-01 a NFR-11 de docs/specs/sdd/requirements.yaml, reutilizando los bounded contexts, agregados, invariantes y términos del glosario de docs/specs/sdd/domain-model.yaml. Actores: tesorero de la ESAL (registra convenios y gastos), director (consulta saldos e informes), donante (recibe el informe), cliente MCP externo (usa las herramientas del servidor financia-mcp) y agente de IA (propone, nunca confirma). Historias prioritarias: P1 registrar donante y convenio con rubros y topes; P1 cargar un soporte y obtener una propuesta de extracción e imputación con confianza por campo; P1 confirmar o corregir y confirmar el gasto con bloqueo de sobre-ejecución y fuera de vigencia; P1 auditar quién, cuándo y qué cambió; P2 consultar la norma con citas verificables y declarar SinFundamento; P2 generar el informe de ejecución por convenio en PDF; P2 exponer las 5 herramientas MCP con los mismos permisos e invariantes que la API. Fuera de alcance: facturación electrónica, integración con bancos o DIAN, aplicación móvil, SSO corporativo, notificaciones, multi-moneda y multi-país. Supuestos: piloto de 50 ESAL, 5 usuarios por ESAL, 20 RPS en la API y 2 RPS en el asistente; soportes PDF/JPG/PNG de hasta 10 MB; moneda COP; respuestas normativas orientativas. Restricciones: monolito modular por contexto, PostgreSQL con pgvector, FastAPI, React, servidor MCP y modelo Gemini 2.5 Flash detrás de un adaptador con fallback simulado."

## Contexto y alcance

Esta especificación de realización no crea requisitos, agregados, términos ni
umbrales nuevos. Implementa y traza los quince requisitos funcionales y los
once requisitos no funcionales ya versionados en
`docs/specs/sdd/requirements.yaml`, y reutiliza los seis bounded contexts, los
ocho agregados, las invariantes `INV-xxx` y el glosario de
`docs/specs/sdd/domain-model.yaml`.

### Cobertura de requisitos funcionales

| Requisito | Capacidad (resumen del enunciado versionado) | Contexto | Agregados | Prioridad | Historia |
| :--- | :--- | :--- | :--- | :--- | :--- |
| RF-01 | Registrar donante con NIT válido y único por organización | GestionFondos | Donante | Must | US1 |
| RF-02 | Registrar convenio con rubros y topes que no superen el monto del convenio | GestionFondos | Convenio | Must | US1 |
| RF-03 | Cargar soporte PDF/JPG/PNG de hasta 10 MB y crear gasto Propuesto | EjecucionGastos | Gasto | Must | US2 |
| RF-04 | Extraer proveedor, NIT, fecha, valor e ítems con confianza por campo | AsistenciaIA | PropuestaExtraccion | Must | US2 |
| RF-05 | Proponer convenio y rubro con saldo resultante, sin confirmar | AsistenciaIA, GestionFondos | PropuestaExtraccion, Convenio | Must | US2 |
| RF-06 | Aceptar o corregir y confirmar el gasto (confirmación humana) | EjecucionGastos, GestionFondos | Gasto, Convenio | Must | US3 |
| RF-07 | Rechazar sobre-ejecución y gastos fuera de vigencia | GestionFondos, EjecucionGastos | Convenio, Gasto | Must | US3 |
| RF-08 | Responder consultas normativas con RAG y citas verificables | AsesoriaNormativa | ConsultaNormativa | Must | US5 |
| RF-09 | Responder "Sin fundamento" si nada supera el umbral de relevancia | AsesoriaNormativa | ConsultaNormativa | Must | US5 |
| RF-10 | Versionar el corpus normativo; las citas conservan su versión | AsesoriaNormativa | DocumentoFuente, ConsultaNormativa | Should | US5 |
| RF-11 | Generar informe de ejecución por convenio y fecha de corte (PDF) | RendicionCuentas | InformeEjecucion | Must | US6 |
| RF-12 | Exponer 5 herramientas MCP con los mismos permisos e invariantes que la API | EjecucionGastos, GestionFondos, RendicionCuentas, AsesoriaNormativa | Gasto, Convenio, InformeEjecucion, ConsultaNormativa | Must | US7 |
| RF-13 | Auditar quién, cuándo y qué cambió, incluida la propuesta del agente | IdentidadAuditoria | RegistroAuditoria | Must | US4 |
| RF-14 | Anular un gasto confirmado con motivo y liberar saldo | EjecucionGastos, GestionFondos | Gasto, Convenio | Should | US8 |
| RF-15 | Limitar gastos administrativos al porcentaje pactado (10 % por defecto) | GestionFondos, EjecucionGastos | Convenio, Gasto | Should | US1, US3 |

### Actores

| Actor | Responsabilidad en el prototipo |
| :--- | :--- |
| Tesorero de la ESAL / Organización | Registra donantes, convenios y gastos; acepta o corrige la propuesta de imputación y confirma el gasto. |
| Director | Consulta saldos disponibles, ejecución presupuestal e informes de ejecución. |
| Donante | Recibe el informe de ejecución del convenio que financia. |
| Cliente MCP externo | Usa las 5 herramientas del servidor `financia-mcp` con los mismos permisos e invariantes que la API. |
| Agente de IA | Extrae campos y propone imputación; nunca confirma y nunca escribe en la base de datos. |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Registrar donante y convenio con rubros y topes (Priority: P1)

Como tesorero de la ESAL / Organización quiero registrar al Donante y su
Convenio con rubros y topes para dejar constituido el Fondo restringido antes
de ejecutar cualquier Gasto.

**Why this priority**: sin Donante y Convenio no existe Rubro, Tope de rubro
ni Saldo disponible; es la base de toda la trazabilidad.

**Independent Test**: se puede probar registrando un Donante con NIT válido y
un Convenio de COP 100.000.000,00 con dos rubros cuyos topes suman exactamente
el monto, y verificando que el Saldo disponible inicial de cada Rubro es su
Tope de rubro.

**Requisitos e invariantes**: RF-01, RF-02, RF-15; INV-DON-01, INV-CON-01,
INV-CON-04; NFR-01, NFR-10.

**Acceptance Scenarios**:

1. **Given** una ESAL / Organización sin Donante con NIT 900.123.456-6,
   **When** el tesorero lo registra con un NIT de 9 dígitos y dígito de
   verificación módulo 11 correcto, **Then** el Donante queda registrado y su
   NIT es único dentro de la organización.
2. **Given** un Donante ya registrado con NIT 900.123.456-6, **When** se
   intenta registrar otro Donante con el mismo NIT en la misma ESAL /
   Organización, **Then** se rechaza y no se crea un segundo Donante
   (INV-DON-01).
3. **Given** un Convenio con monto COP 100.000.000,00, **When** se registran
   rubros con topes de COP 60.000.000,00 y COP 40.000.000,00, **Then** el
   Convenio se acepta porque la suma de topes es igual al monto
   (INV-CON-01).
4. **Given** un Convenio con monto COP 100.000.000,00, **When** se intentan
   registrar rubros cuyos topes suman COP 100.000.000,01, **Then** se rechaza
   el Convenio y no se persiste ningún Rubro (INV-CON-01).
5. **Given** un Convenio sin porcentaje administrativo explícito, **When** se
   registra, **Then** el límite de Gastos administrativos queda en 10 % del
   monto, es decir COP 10.000.000,00 para un monto de COP 100.000.000,00
   (RF-15, INV-CON-04).
6. **Given** 20 RPS sostenidos durante 10 minutos sobre las operaciones de
   registro y consulta de Donante y Convenio, **When** se mide la latencia,
   **Then** P95 ≤ 300 ms y P99 ≤ 800 ms (NFR-01).
7. **Given** 100 intentos de acceso a Donante o Convenio desde una ESAL /
   Organización distinta, **When** se ejecutan las pruebas de aislamiento,
   **Then** hay 0 fugas de datos entre organizaciones (NFR-10).

---

### User Story 2 - Cargar soporte y obtener propuesta de extracción e imputación (Priority: P1)

Como tesorero quiero cargar el Soporte del Gasto y recibir una Propuesta de
imputación con convenio, Rubro, saldo resultante y Confianza por campo, para
revisarla antes de confirmar.

**Why this priority**: convierte un documento en información estructurada sin
ejecutar presupuesto; es el aporte central de la Asistencia IA.

**Independent Test**: se puede probar cargando un Soporte PDF de 2 MB y
verificando que se crea un Gasto en estado Propuesto y una PropuestaExtraccion
inmutable con Confianza entre 0 y 1 en cada campo extraído.

**Requisitos e invariantes**: RF-03, RF-04, RF-05; INV-PRO-01; NFR-03, NFR-06,
NFR-08.

**Acceptance Scenarios**:

1. **Given** un tesorero autenticado, **When** carga un Soporte PDF de 2 MB,
   **Then** se crea un Gasto en estado Propuesto y una PropuestaExtraccion con
   proveedor, NIT, fecha, valor e ítems, cada uno con Confianza entre 0 y 1.
2. **Given** un Soporte JPG de exactamente 10 MB, **When** se carga, **Then**
   se acepta; **Given** un archivo de 10.000.001 bytes o un formato distinto
   de PDF/JPG/PNG, **When** se carga, **Then** se rechaza con
   `SOPORTE_INVALIDO` y no se crea Gasto.
3. **Given** una PropuestaExtraccion emitida, **When** se intenta modificar,
   **Then** se rechaza porque es inmutable y conserva el modelo y la versión
   del prompt usados (INV-PRO-01).
4. **Given** un Soporte ya cargado y clasificado, **When** la Asistencia IA
   propone convenio y Rubro, **Then** la propuesta incluye el Saldo disponible
   resultante sin descontar nada todavía; el Saldo disponible solo cambia con
   la confirmación humana (RF-05).
5. **Given** 50 Soportes de hasta 10 MB, **When** se ejecuta la extracción,
   **Then** P95 ≤ 12.000 ms y P99 ≤ 20.000 ms (NFR-03), y la exactitud es
   ≥ 90 % de los campos y ≥ 95 % en NIT y valor (NFR-08).
6. **Given** un proveedor LLM que responde 503, **When** se solicita la
   extracción, **Then** se hacen 3 reintentos a 1 s, 2 s y 4 s; tras 5 fallos
   en 60 s el circuito se abre 30 s; el aviso al tesorero ocurre en
   ≤ 1.000 ms y queda disponible el registro manual del Gasto (NFR-06).

---

### User Story 3 - Confirmar o corregir y confirmar el Gasto con bloqueo de sobre-ejecución y fuera de vigencia (Priority: P1)

Como tesorero quiero aceptar o corregir la Propuesta de imputación y confirmar
el Gasto, para ejecutar el Fondo restringido sin sobre-ejecutar el Rubro ni
salir de la vigencia del Convenio.

**Why this priority**: la Confirmación es el acto humano que ejecuta el
presupuesto; las invariantes de tope, vigencia y límite administrativo son la
razón de ser del copiloto.

**Independent Test**: se puede probar confirmando un Gasto de COP 500.000,00
contra un Saldo disponible de COP 6.000.000,00 y verificando que el nuevo
Saldo disponible es COP 5.500.000,00; luego confirmando COP 2.500.000,00
contra COP 2.100.000,00 y verificando el rechazo `SOBRE_EJECUCION`.

**Requisitos e invariantes**: RF-06, RF-07, RF-15; INV-CON-02, INV-CON-03,
INV-CON-04, INV-GAS-01, INV-GAS-02; NFR-01, NFR-04, NFR-11.

**Acceptance Scenarios**:

1. **Given** un Gasto Propuesto de COP 500.000,00 con Saldo disponible de
   COP 6.000.000,00 y fecha del Soporte dentro de la vigencia, **When** un
   humano confirma, **Then** el Gasto pasa a Confirmado y el Saldo disponible
   queda en COP 5.500.000,00.
2. **Given** una Propuesta de imputación a un Rubro equivocado, **When** el
   tesorero corrige el Rubro antes de confirmar, **Then** el Gasto se imputa
   al Rubro corregido y el Saldo disponible del Rubro original no cambia.
3. **Given** un Gasto de COP 2.500.000,00 contra un Saldo disponible de
   COP 2.100.000,00, **When** se intenta confirmar, **Then** se rechaza con
   `SOBRE_EJECUCION`, el Gasto sigue en estado Propuesto y el Saldo disponible
   permanece en COP 2.100.000,00 (INV-CON-02).
4. **Given** un Soporte cuya fecha es un día anterior al inicio o un día
   posterior al fin de la vigencia, **When** se intenta confirmar, **Then** se
   rechaza con `FUERA_DE_VIGENCIA`; si la fecha coincide exactamente con el
   inicio o con el fin, se acepta (INV-CON-03).
5. **Given** un Convenio con límite administrativo de 10 % sobre
   COP 10.000.000,00, **When** se confirma un Gasto administrativo de
   COP 1.000.000,00, **Then** se acepta; **When** se intenta confirmar uno de
   COP 1.000.000,01, **Then** se rechaza con `LIMITE_ADMINISTRATIVO`
   (INV-CON-04, RF-15).
6. **Given** un Gasto Confirmado, **When** se intenta editar su valor o su
   imputación, **Then** se rechaza con `GASTO_CONFIRMADO_INMUTABLE`
   (INV-GAS-02).
7. **Given** 50 confirmaciones simultáneas sobre el mismo Rubro con Saldo
   disponible de COP 1.000.000,00, **When** se ejecutan en paralelo, **Then**
   hay 0 sobre-ejecuciones y el Saldo disponible nunca queda negativo
   (NFR-11).
8. **Given** 20 RPS en la API y 2 RPS en el asistente durante 10 minutos,
   **When** se confirma y consulta, **Then** la tasa de respuestas 5xx es
   ≤ 0,5 % (NFR-04) y la confirmación cumple P95 ≤ 300 ms y P99 ≤ 800 ms
   (NFR-01).
9. **Given** una Propuesta de imputación sin Confirmación humana, **When**
   transcurre el tiempo o el agente la vuelve a proponer, **Then** el Gasto
   sigue Propuesto y ningún Saldo disponible cambia (RF-06).

---

### User Story 4 - Auditar quién, cuándo y qué cambió (Priority: P1)

Como director quiero consultar la bitácora de cambios para saber quién,
cuándo y qué cambió, incluida la propuesta del agente, sin poder alterar el
historial.

**Why this priority**: la auditoría es la evidencia que sostiene la confianza
del Donante y el cumplimiento del RTE; sin ella no hay trazabilidad.

**Independent Test**: se puede probar registrando un Donante, cargando un
Soporte, generando una Propuesta de imputación y confirmando un Gasto; luego
se consulta la bitácora y se verifica que aparecen las cuatro acciones con
actor, fecha y cambio, y que un intento de edición o borrado se rechaza.

**Requisitos e invariantes**: RF-13; INV-AUD-01; NFR-01, NFR-10.

**Acceptance Scenarios**:

1. **Given** una ESAL / Organización con actividad, **When** se registra un
   Donante, se carga un Soporte, se emite una Propuesta de imputación y se
   confirma un Gasto, **Then** la bitácora registra las cuatro acciones con
   UsuarioId, OrganizacionId, fecha, acción y cambio, incluida la propuesta
   del agente (INV-AUD-01).
2. **Given** un Registro de auditoría existente, **When** se intenta
   actualizarlo o eliminarlo, **Then** se rechaza y el registro permanece
   intacto; la bitácora es de solo anexado (INV-AUD-01).
3. **Given** 100 consultas de auditoría desde una ESAL / Organización
   distinta, **When** se ejecutan las pruebas de aislamiento, **Then** hay
   0 registros visibles de otra organización (NFR-10).
4. **Given** 20 RPS sostenidos durante 10 minutos sobre la consulta de
   auditoría, **When** se mide la latencia, **Then** P95 ≤ 300 ms y
   P99 ≤ 800 ms (NFR-01).
5. **Given** una acción registrada, **When** se inspecciona el log JSON,
   **Then** incluye `request_id` y `trace_id`, y no incluye datos personales
   ni el contenido de documentos.

---

### User Story 5 - Consultar la norma con citas verificables y declarar SinFundamento (Priority: P2)

Como tesorero quiero consultar la norma aplicable y recibir una respuesta
Fundamentada con Citas verificables, o `SinFundamento` si el Corpus normativo
no alcanza el umbral de relevancia, para no actuar sobre una conclusión
inventada.

**Why this priority**: la Asesoría Normativa reduce el riesgo de incumplimiento
del RTE, pero no bloquea el flujo principal de gastos.

**Independent Test**: se puede probar una consulta cuyo mejor Fragmento tiene
puntaje 0,90 y verificar que la respuesta es Fundamentada con al menos una
Cita; luego una consulta cuyos Fragmentos puntúan 0,60 y verificar que la
respuesta es SinFundamento y no contiene conclusión normativa.

**Requisitos e invariantes**: RF-08, RF-09, RF-10; INV-NOR-01, INV-DOC-01;
NFR-02, NFR-09.

**Acceptance Scenarios**:

1. **Given** una Consulta normativa sobre el RTE, **When** el mejor Fragmento
   del Corpus normativo tiene puntaje 0,90, **Then** la respuesta es
   Fundamentada e incluye al menos una Cita con documento, versión, artículo o
   sección, Fragmento y puntaje (INV-NOR-01).
2. **Given** una Consulta normativa, **When** ningún Fragmento supera el
   umbral de relevancia de 0,75, **Then** la respuesta es SinFundamento y no
   contiene conclusión normativa (RF-09, INV-NOR-01).
3. **Given** un Fragmento con puntaje exactamente 0,75, **When** se evalúa la
   relevancia, **Then** no supera el umbral y no fundamenta la respuesta
   (INV-NOR-01).
4. **Given** una Cita emitida sobre la versión 1 de un DocumentoFuente,
   **When** se publica la versión 2, **Then** la Cita conserva la versión 1
   que la originó (RF-10, INV-DOC-01).
5. **Given** 30 preguntas de referencia dentro del Corpus normativo, **When**
   se evalúa la calidad, **Then** ≥ 85 % son correctas con Cita y el 100 % de
   las respuestas Fundamentadas tienen Cita (NFR-09); **Given** 10 preguntas
   fuera del Corpus, **Then** ≥ 90 % se responden SinFundamento (NFR-09).
6. **Given** 2 RPS con preguntas de referencia, **When** se mide la latencia
   del asistente, **Then** P95 ≤ 6.000 ms, P99 ≤ 10.000 ms y el primer token
   P95 ≤ 2.000 ms (NFR-02).

---

### User Story 6 - Generar el informe de ejecución por convenio en PDF (Priority: P2)

Como director quiero generar el Informe de ejecución de un Convenio a una
fecha de corte y entregarlo al Donante en PDF, para rendir cuentas de la
Ejecución presupuestal.

**Why this priority**: cierra el ciclo con el Donante, pero depende de que
existan Convenio, Gasto y Confirmación.

**Independent Test**: se puede probar un Convenio con tres Gastos Confirmados
y un Gasto Anulado, generando el informe a la fecha de corte y verificando que
el total es la suma de sus líneas, que el Anulado no suma y que el PDF queda
inmutable.

**Requisitos e invariantes**: RF-11; INV-INF-01; NFR-01.

**Acceptance Scenarios**:

1. **Given** un Convenio con Gastos Confirmados y un Gasto Anulado, **When**
   se genera el Informe de ejecución a una Fecha de corte, **Then** el
   informe incluye los Gastos Confirmados, sus Soportes, totales y Saldos
   disponibles, excluye el Anulado y el total es exactamente la suma de sus
   LineaInforme (INV-INF-01).
2. **Given** un Informe de ejecución emitido, **When** se intenta modificar
   una LineaInforme o el total, **Then** se rechaza porque el informe emitido
   es inmutable (INV-INF-01).
3. **Given** un Informe de ejecución emitido a la Fecha de corte
   2026-11-30, **When** se genera otro a la Fecha de corte 2026-12-31,
   **Then** se crea un informe nuevo y el anterior permanece sin cambios
   (INV-INF-01).
4. **Given** un Informe de ejecución en PDF, **When** el Donante lo recibe,
   **Then** el PDF contiene convenio, Fecha de corte, Gastos, Soportes,
   totales y Saldos disponibles.
5. **Given** 20 RPS sostenidos durante 10 minutos sobre la consulta de
   informes, **When** se mide la latencia, **Then** P95 ≤ 300 ms y
   P99 ≤ 800 ms (NFR-01).

---

### User Story 7 - Exponer las 5 herramientas MCP con los mismos permisos e invariantes que la API (Priority: P2)

Como cliente MCP externo quiero usar las 5 herramientas del servidor
`financia-mcp` para operar el negocio sin saltarme permisos ni invariantes,
mientras el agente de IA sigue sin poder confirmar ni escribir en la base de
datos.

**Why this priority**: habilita la automatización asistida, pero el flujo
humano de la API debe existir primero.

**Independent Test**: se puede probar cada una de las 5 herramientas contra el
servidor MCP y verificar que una confirmación que sobre-ejecuta un Rubro
devuelve el mismo `SOBRE_EJECUCION` que la API y deja el Saldo disponible
intacto.

**Requisitos e invariantes**: RF-12; INV-CON-02, INV-CON-03, INV-CON-04,
INV-GAS-01, INV-GAS-02; NFR-10.

**Acceptance Scenarios**:

1. **Given** el servidor `financia-mcp` en ejecución, **When** un cliente MCP
   externo lista las herramientas, **Then** encuentra exactamente 5
   herramientas y cada una declara entradas, salidas, errores y permisos.
2. **Given** una herramienta MCP que confirma un Gasto, **When** la
   confirmación dejaría el Saldo disponible por debajo de cero, **Then** la
   herramienta devuelve `SOBRE_EJECUCION` y el Saldo disponible no cambia,
   igual que la API (INV-CON-02).
3. **Given** una herramienta MCP que consulta o modifica datos de una ESAL /
   Organización, **When** el cliente intenta operar sobre otra organización,
   **Then** se rechaza y hay 0 fugas en 100 pruebas entre organizaciones
   (NFR-10).
4. **Given** el agente de IA como cliente MCP, **When** intenta confirmar un
   Gasto sin un humano, **Then** la Confirmación se rechaza y el Gasto sigue
   Propuesto; el agente nunca escribe directamente en la base de datos.

---

### User Story 8 - Anular un Gasto confirmado con motivo y liberar saldo (Priority: P3)

Como tesorero quiero anular con motivo un Gasto Confirmado erróneo para
liberar el Saldo disponible sin borrar la trazabilidad.

**Why this priority**: es la única vía de reversión; no bloquea el flujo
principal, pero evita que un error contamine el informe del Donante.

**Independent Test**: se puede probar anulando un Gasto Confirmado de
COP 500.000,00 y verificando que el Saldo disponible vuelve a su valor previo
y que el intento de editar el Gasto se rechaza.

**Requisitos e invariantes**: RF-14; INV-GAS-02; NFR-01.

**Acceptance Scenarios**:

1. **Given** un Gasto Confirmado de COP 500.000,00 que había dejado el Saldo
   disponible en COP 5.500.000,00, **When** se anula con motivo, **Then** el
   Gasto pasa a Anulado y el Saldo disponible vuelve a COP 6.000.000,00.
2. **Given** un Gasto Confirmado, **When** se intenta editar su valor en lugar
   de anularlo, **Then** se rechaza con `GASTO_CONFIRMADO_INMUTABLE`
   (INV-GAS-02).
3. **Given** un Gasto Confirmado, **When** se intenta anular sin motivo,
   **Then** se rechaza y el Saldo disponible no cambia.
4. **Given** 20 RPS sostenidos durante 10 minutos sobre la anulación, **When**
   se mide la latencia, **Then** P95 ≤ 300 ms y P99 ≤ 800 ms (NFR-01).

---

### Edge Cases

- NIT con dígito de verificación módulo 11 inválido: se rechaza; NIT repetido
  en la misma ESAL / Organización: se rechaza (INV-DON-01).
- Suma de topes de Rubro exactamente igual al monto del Convenio: se acepta;
  un céntimo por encima (COP 0,01): se rechaza (INV-CON-01).
- Soporte de exactamente 10 MB: se acepta; 10.000.001 bytes o formato
  distinto de PDF/JPG/PNG: se rechaza con `SOPORTE_INVALIDO` (RF-03).
- Fecha del Soporte exactamente en el inicio o en el fin de la vigencia: se
  acepta; un día fuera: se rechaza con `FUERA_DE_VIGENCIA` (INV-CON-03).
- Gasto administrativo exactamente en el 10 %: se acepta; COP 0,01 por
  encima: se rechaza con `LIMITE_ADMINISTRATIVO` (INV-CON-04).
- Fragmento con puntaje exactamente 0,75: no supera el umbral y no fundamenta
  la respuesta (INV-NOR-01).
- Corpus normativo vacío o sin Fragmentos por encima de 0,75: la respuesta es
  SinFundamento, sin conclusión normativa (RF-09).
- Proveedor LLM con 503 o tiempo de espera agotado: 3 reintentos (1 s, 2 s,
  4 s), circuito abierto 30 s tras 5 fallos en 60 s, aviso ≤ 1.000 ms y
  registro manual disponible (NFR-06).
- 50 confirmaciones simultáneas sobre el mismo Rubro: 0 sobre-ejecuciones y
  Saldo disponible nunca negativo (NFR-11).
- Gasto Anulado: no suma en el Informe de ejecución ni consume Saldo
  disponible (INV-GAS-02, INV-INF-01).

## Requirements *(mandatory)*

### Functional Requirements

- **RF-01** — El sistema MUST registrar un Donante con NIT de 9 dígitos y
  dígito de verificación módulo 11, único por ESAL / Organización
  (GestionFondos; Donante; INV-DON-01).
- **RF-02** — El sistema MUST registrar un Convenio con Rubros y Topes de
  rubro cuya suma no supere el monto del Convenio (GestionFondos; Convenio;
  INV-CON-01).
- **RF-03** — El sistema MUST cargar un Soporte PDF/JPG/PNG de hasta 10 MB y
  crear un Gasto en estado Propuesto (EjecucionGastos; Gasto; INV-GAS-01).
- **RF-04** — El sistema MUST extraer proveedor, NIT, fecha, valor e ítems
  del Soporte con Confianza por campo (AsistenciaIA; PropuestaExtraccion;
  INV-PRO-01).
- **RF-05** — El sistema MUST proponer Convenio y Rubro con el Saldo
  disponible resultante, sin confirmar ni modificar el Saldo disponible
  (AsistenciaIA, GestionFondos; PropuestaExtraccion, Convenio; INV-PRO-01).
- **RF-06** — El sistema MUST permitir aceptar o corregir la Propuesta de
  imputación y confirmar el Gasto con Confirmación humana (EjecucionGastos,
  GestionFondos; Gasto, Convenio; INV-GAS-01).
- **RF-07** — El sistema MUST rechazar la sobre-ejecución con
  `SOBRE_EJECUCION` y los Gastos fuera de la vigencia con
  `FUERA_DE_VIGENCIA` (GestionFondos, EjecucionGastos; Convenio, Gasto;
  INV-CON-02, INV-CON-03).
- **RF-08** — El sistema MUST responder Consultas normativas con RAG y Citas
  verificables (AsesoriaNormativa; ConsultaNormativa; INV-NOR-01).
- **RF-09** — El sistema MUST responder SinFundamento cuando ningún Fragmento
  supera el umbral de relevancia de 0,75 (AsesoriaNormativa;
  ConsultaNormativa; INV-NOR-01).
- **RF-10** — El sistema MUST versionar el Corpus normativo y conservar en
  cada Cita la versión del DocumentoFuente que la originó (AsesoriaNormativa;
  DocumentoFuente, ConsultaNormativa; INV-DOC-01).
- **RF-11** — El sistema MUST generar el Informe de ejecución por Convenio y
  Fecha de corte en PDF (RendicionCuentas; InformeEjecucion; INV-INF-01).
- **RF-12** — El sistema MUST exponer 5 herramientas MCP con los mismos
  permisos e invariantes que la API (EjecucionGastos, GestionFondos,
  RendicionCuentas, AsesoriaNormativa; Gasto, Convenio, InformeEjecucion,
  ConsultaNormativa).
- **RF-13** — El sistema MUST auditar quién, cuándo y qué cambió, incluida la
  propuesta del agente, en una bitácora de solo anexado (IdentidadAuditoria;
  RegistroAuditoria; INV-AUD-01).
- **RF-14** — El sistema MUST anular un Gasto Confirmado con motivo y liberar
  el Saldo disponible, sin permitir su edición (EjecucionGastos,
  GestionFondos; Gasto, Convenio; INV-GAS-02).
- **RF-15** — El sistema MUST limitar los Gastos administrativos al
  porcentaje pactado del monto del Convenio, 10 % por defecto, y rechazar con
  `LIMITE_ADMINISTRATIVO` lo que lo supere (GestionFondos, EjecucionGastos;
  Convenio, Gasto; INV-CON-04).

### Non-Functional Requirements

- **NFR-01** — Latencia API: P95 ≤ 300 ms y P99 ≤ 800 ms con 20 RPS
  sostenidos durante 10 minutos, medido con k6.
- **NFR-02** — Latencia asistente: P95 ≤ 6.000 ms, P99 ≤ 10.000 ms y primer
  token P95 ≤ 2.000 ms con 2 RPS y preguntas de referencia.
- **NFR-03** — Latencia de extracción: P95 ≤ 12.000 ms y P99 ≤ 20.000 ms
  sobre un conjunto de 50 Soportes de hasta 10 MB.
- **NFR-04** — Throughput: 20 RPS en la API y 2 RPS en el asistente en
  paralelo durante 10 minutos, con tasa de respuestas 5xx ≤ 0,5 %.
- **NFR-05** — Disponibilidad ≥ 99,5 % mensual, equivalente a ≤ 219 minutos
  de caída, medida con monitor sintético cada 60 s.
- **NFR-06** — Tolerancia a fallos LLM: 3 reintentos a 1 s, 2 s y 4 s;
  circuito abierto 30 s tras 5 fallos en 60 s; aviso ≤ 1.000 ms; registro
  manual disponible.
- **NFR-07** — Recuperación: RPO ≤ 24 h y RTO ≤ 4 h, verificados con
  simulacro de restauración.
- **NFR-08** — Exactitud de extracción ≥ 90 % de los campos y ≥ 95 % en NIT
  y valor, sobre 50 Soportes etiquetados.
- **NFR-09** — Fundamentación RAG: ≥ 85 % de respuestas correctas con Cita;
  100 % de respuestas Fundamentadas con Cita; ≥ 90 % de respuestas
  SinFundamento fuera del Corpus normativo, sobre 30 + 10 preguntas de
  referencia.
- **NFR-10** — Seguridad y aislamiento: 0 fugas en 100 pruebas entre
  organizaciones; TLS ≥ 1.2; AES-256 en reposo.
- **NFR-11** — Consistencia concurrente: 0 sobre-ejecuciones con 50
  confirmaciones simultáneas.

### Errores de negocio

Los siguientes son identificadores técnicos de rechazo, no términos nuevos
del glosario. Se devuelven con formato Problem Details (RFC 9457).

| Código | Condición | Invariante o requisito |
| :--- | :--- | :--- |
| `SOBRE_EJECUCION` | El Gasto deja el Saldo disponible del Rubro por debajo de cero. | INV-CON-02, RF-07 |
| `FUERA_DE_VIGENCIA` | La fecha del Soporte está fuera de la vigencia del Convenio. | INV-CON-03, RF-07 |
| `LIMITE_ADMINISTRATIVO` | El Gasto administrativo supera el porcentaje pactado. | INV-CON-04, RF-15 |
| `SOPORTE_INVALIDO` | El Soporte supera 10 MB o no es PDF/JPG/PNG. | RF-03 |
| `GASTO_CONFIRMADO_INMUTABLE` | Se intenta editar un Gasto Confirmado. | INV-GAS-02, RF-14 |

### Key Entities

Todos los agregados y objetos de valor provienen de
`docs/specs/sdd/domain-model.yaml`; esta especificación no crea entidades.

- **Donante** (GestionFondos): NIT y TipoDonante; invariante INV-DON-01.
- **Convenio** (GestionFondos): monto, vigencia, Rubros, Topes de rubro,
  contador de ejecución y límite de Gastos administrativos; invariantes
  INV-CON-01..INV-CON-04.
- **Gasto** (EjecucionGastos): Dinero, Proveedor, DocumentoSoporte,
  Imputacion y EstadoGasto (Propuesto, Confirmado, Anulado); invariantes
  INV-GAS-01..INV-GAS-02.
- **PropuestaExtraccion** (AsistenciaIA): CampoExtraido y Confianza;
  invariante INV-PRO-01.
- **ConsultaNormativa** (AsesoriaNormativa): Cita y EstadoRespuesta
  (Fundamentada, SinFundamento); invariante INV-NOR-01.
- **DocumentoFuente** (AsesoriaNormativa): Fragmento, VersionDocumento y
  TipoFuente; invariante INV-DOC-01.
- **InformeEjecucion** (RendicionCuentas): LineaInforme, FechaCorte y Dinero;
  invariante INV-INF-01.
- **RegistroAuditoria** (IdentidadAuditoria): UsuarioId, OrganizacionId y
  Accion; invariante INV-AUD-01.

## Success Criteria *(mandatory)*

### Measurable Outcomes

| Criterio verificable | Requisito | Verificación |
| :--- | :--- | :--- |
| P95 ≤ 300 ms y P99 ≤ 800 ms con 20 RPS durante 10 minutos. | NFR-01 | Script de carga en `scripts/`; salida en `evidence/e2/`. |
| P95 ≤ 6.000 ms, P99 ≤ 10.000 ms y primer token P95 ≤ 2.000 ms con 2 RPS. | NFR-02 | Script de carga del asistente; salida en `evidence/e2/`. |
| P95 ≤ 12.000 ms y P99 ≤ 20.000 ms sobre 50 Soportes de hasta 10 MB. | NFR-03 | Script de extracción; salida en `evidence/e2/`. |
| 20 RPS API + 2 RPS asistente durante 10 minutos con 5xx ≤ 0,5 %. | NFR-04 | Script de carga combinada; salida en `evidence/e2/`. |
| Disponibilidad ≥ 99,5 % mensual (≤ 219 minutos de caída). | NFR-05 | Monitor sintético cada 60 s; reporte mensual en `evidence/e2/`. |
| 3 reintentos (1 s, 2 s, 4 s), circuito abierto 30 s tras 5 fallos en 60 s, aviso ≤ 1.000 ms. | NFR-06 | Prueba con proveedor simulado 503; salida en `evidence/e2/`. |
| RPO ≤ 24 h y RTO ≤ 4 h. | NFR-07 | Simulacro de restauración; salida en `evidence/e2/`. |
| ≥ 90 % de campos y ≥ 95 % en NIT y valor sobre 50 Soportes etiquetados. | NFR-08 | Script de exactitud; salida en `evidence/e2/`. |
| ≥ 85 % correctas con Cita; 100 % de Fundamentadas con Cita; ≥ 90 % SinFundamento fuera del Corpus. | NFR-09 | Script de calidad RAG sobre 30 + 10 preguntas; salida en `evidence/e2/`. |
| 0 fugas en 100 pruebas entre organizaciones; TLS ≥ 1.2; AES-256 en reposo. | NFR-10 | Suite de aislamiento y configuración; salida en `evidence/e2/`. |
| 0 sobre-ejecuciones con 50 confirmaciones simultáneas. | NFR-11 | Script de concurrencia; salida en `evidence/e2/`. |
| El 100 % de las Confirmaciones que dejarían el Saldo disponible negativo se rechazan con `SOBRE_EJECUCION`. | RF-07, INV-CON-02 | Pruebas automatizadas y evidencia de la corrida. |
| Un Gasto se registra desde el Soporte hasta la Confirmación en menos de 3 minutos. | RF-03, RF-06 | Prueba de flujo completo con tiempo medido. |
| El 100 % de los Informes de ejecución emitidos tienen un total igual a la suma de sus LineaInforme. | RF-11, INV-INF-01 | Pruebas automatizadas y evidencia de la corrida. |

## Fuera de alcance

Quedan explícitamente fuera del prototipo del Entregable 2:

- Facturación electrónica.
- Integración con bancos o con la DIAN.
- Aplicación móvil.
- SSO corporativo.
- Notificaciones.
- Multi-moneda.
- Multi-país.

## Assumptions

- **SUP-01**: piloto de 50 ESAL con hasta 5 usuarios cada una, pico de 20 RPS
  en la API y 2 RPS en el asistente.
- **SUP-02**: Soportes PDF/JPG/PNG de hasta 10 MB, moneda COP.
- **SUP-03**: las respuestas normativas son orientativas; nunca constituyen
  concepto jurídico.
- La confirmación del Gasto y el registro de ejecución en el Convenio ocurren
  en la misma transacción con bloqueo optimista sobre la columna `version` del
  Convenio.
- La fecha del Gasto es la fecha del Soporte.
- La Asistencia IA solo propone; la Confirmación es humana y el agente nunca
  escribe en la base de datos.

## Restricciones de realización

Estas restricciones no crean requisitos: son decisiones de arquitectura ya
cerradas para el Entregable 2.

- Monolito modular por bounded context:
  `src/financia/contexts/<contexto>/{domain,application,infrastructure}`,
  `src/financia/api` y `src/financia/shared`.
- Python 3.12, FastAPI, SQLAlchemy 2 async y PostgreSQL 16 con pgvector.
- React 18 con Vite en JavaScript en `web/`.
- Servidor MCP propio con el SDK Python `mcp` en `src/financia_mcp/`.
- Modelo Gemini 2.5 Flash de Google AI Studio detrás del puerto
  `LLMProvider`, con adaptador real y adaptador simulado.
- Dinero `Decimal(14,2)` COP no negativo; NIT de 9 dígitos más dígito de
  verificación módulo 11.
- Códigos de error en formato Problem Details (RFC 9457).
- Logs JSON con `request_id` y `trace_id`, sin datos personales ni contenido
  de documentos.
- Umbral de relevancia RAG de 0,75, aplicado según INV-NOR-01: un Fragmento
  fundamenta solo si su puntaje supera 0,75.
