# Prompt Logbook — FinancIA

Bitácora de sesiones de desarrollo asistido con IA para el Entregable 1
(ISIA 2026-II, Grupo 3). Registra los prompts usados, qué falló, cómo se
refinó y qué artefacto produjo cada sesión. Cada integrante agrega sus
propias sesiones con la plantilla del final.

**Regla del proyecto (constitución):** toda salida de IA se valida con un
verificador determinista externo (`rtm-audit`, reglas A1–A9) antes de
hacer commit. El commit solo se hace con 0 errores.

---

## 1. Técnicas de prompt engineering usadas

| Técnica | Dónde se aplicó | Por qué |
| :--- | :--- | :--- |
| Contexto anclado en documentos | Ideación y reparto (enunciado en imagen y PDF) | Evita que la IA asuma alcances o fechas que el enunciado no dice |
| Rol con restricciones | Modelo DDD y requisitos ("solo términos del glosario; cada agregado con invariantes") | Reduce términos y agregados inventados |
| Ejemplo narrativo (one-shot) | Extracción de reglas de negocio a partir de un caso de tesorería | Hace explícitas reglas que el usuario no enumera |
| Cadena de razonamiento | Derivar umbrales de NFR desde supuestos de carga (SUP-01) | Cada número queda justificado y trazable a un supuesto |
| Razonamiento extendido | Caso borde: invariante de tope entre Convenio y Gasto con confirmaciones concurrentes | Problema con varias soluciones válidas (agregado grande, servicio de dominio, bloqueo) que exige comparar alternativas |

## 2. Configuración de Skills/Tools

Dos Skills reutilizables combinan un `SKILL.md` (instrucciones para el
asistente) con un script Python determinista, para que la verificación no
dependa del propio modelo que generó el contenido.

| Skill | Ubicación | Entrada | Salida |
| :--- | :--- | :--- | :--- |
| 1. ddd-bdd-impact | `.claude/skills/ddd-bdd-impact/` | Agregado, término, contexto o renombre | Invariantes, requisitos y escenarios afectados; renombre aplicado con `--apply` |
| 2. rtm-audit | `.claude/skills/rtm-audit/` | `domain-model.yaml`, `requirements.yaml`, `*.feature` | Reporte de errores (reglas A1–A9) y RTM regenerada con `--write` |

### Reglas de la Skill 2 (rtm-audit)

| Regla | Verifica |
| :--- | :--- |
| A1 | Sintaxis Gherkin (`# language: es`, `Funcionalidad:`, pasos con palabra clave) |
| A2 | Requisito sin escenario |
| A3 | Escenario sin requisito o con id inexistente |
| A4 | Agregado o contexto inexistente (alucinado) |
| A5 | Escenario fuera del alcance de su requisito |
| A6 | Agregado usado sin declarar su contexto |
| A7 | Término fuera del lenguaje ubicuo |
| A8 | NFR sin número, latencia sin P95/P99 o umbral no verificado en escenarios |
| A9 | RTM desactualizada respecto a las etiquetas |

### Flujo de uso

```
Cambio de negocio
   → Skill 1 (ddd-bdd-impact) lista lo afectado
   → el equipo (o la IA) propone el diff
   → revisión humana
   → Skill 2 (rtm-audit --write) audita y regenera la RTM
   → commit solo con 0 errores
```

Las mutaciones M1–M6 se ejecutan sobre una copia del repositorio
(`evidence/regresion-auditor.md`) y funcionan como pruebas de regresión
del auditor.

### Comandos de referencia

```bash
# Skill 1: impacto de un cambio de dominio
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --agregado Convenio
.venv/bin/python .claude/skills/ddd-bdd-impact/scripts/ddd_bdd_impact.py --renombrar Donante=Benefactor --apply

# Skill 2: auditoría + regeneración de RTM
.venv/bin/python .claude/skills/rtm-audit/scripts/rtm_audit.py --write
```

## 3. Resumen de iteraciones

| # | Objetivo | Qué falló o quedó ambiguo | Refinamiento | Resultado |
| :--- | :--- | :--- | :--- | :--- |
| PL-01 | Ideas de proyecto | Ideas sin considerar equipo ni tiempo | Se agregó "4 personas, 4 semanas" | MVP acotado de la idea ESAL |
| PL-02 | Reglas de negocio | ¿Advertir o bloquear un gasto que supera el saldo? | Decisión explícita: bloquear | RF-07 |
| PL-03 | Reparto del trabajo | El plan asumió 4 semanas; la Entrega 1 vence el 30 nov y es solo de especificación | Anclar el prompt en el PDF del enunciado | Reparto por secciones y cronograma de 3 días |
| PL-04 | Modelo DDD y RF | RF-05 y RF-06 usaban Convenio sin declarar su contexto (detectado por la Skill 2) | Se declaró Gestión de Fondos en ambos | Auditoría con 0 errores |
| PL-05 | NFR cuantitativos | Un umbral de latencia cambiado en el escenario no era detectado | Regla A8 endurecida | La mutación se detecta |
| PL-06 | Cambio de alcance (RF-15) | Estado intermedio con requisito sin escenario y término no definido | Propagación con Skill 1 | RF-15 especificado y trazado |

---

## 4. Sesiones por integrante

### Sebastian Ortiz Gonzalez — coordinación, problema de negocio, arquitectura

**PL-01 — Ideación del proyecto**

- **Técnica:** contexto anclado en documentos.
- **Prompt (resumen):** "Lee el enunciado del curso en el PDF adjunto.
  Con el equipo de 4 personas y 4 semanas de la imagen, propone 3 ideas de
  proyecto de software con IA para un problema real en Colombia. No inventes
  fechas ni alcances que no estén en el enunciado."
- **Qué falló:** la primera ronda propuso ideas sin considerar el tamaño del
  equipo ni el tiempo (defecto D1).
- **Refinamiento:** se re-ancló el prompt en el enunciado y se agregó la
  restricción de equipo/tiempo.
- **Artefacto:** MVP acotado de FinancIA (sección 2 del informe).

**PL-03 — Reparto del trabajo**

- **Técnica:** contexto anclado en documentos.
- **Prompt (resumen):** "Con base en el PDF del enunciado, reparte las
  secciones de la Entrega 1 entre 4 personas. La entrega vence el 30 de
  noviembre y es solo de especificación."
- **Qué falló:** un intento anterior produjo un plan de 4 semanas para el
  proyecto completo, no para la Entrega 1.
- **Artefacto:** reparto por secciones y cronograma de 3 días.

**Arquitectura (vista de contenedores)**

- **Técnica:** rol con restricciones ("monolito modular por bounded context;
  el agente nunca escribe la BD; LLM detrás de capa anticorrupción").
- **Artefacto:** `docs/specs/diagrams/arquitectura.mmd`.

### Jonathan David Moncaleano Angel — modelo de dominio (DDD) y Skill 1

**PL-04 — Modelo de dominio**

- **Técnica:** rol con restricciones.
- **Prompt (resumen):** "Actúa como arquitecto DDD. Con el glosario adjunto,
  define bounded contexts, agregados y objetos de valor para FinancIA.
  Solo usa términos del glosario; cada agregado debe declarar sus
  invariantes. No inventes agregados."
- **Qué falló:** la primera versión generó RF-05 y RF-06 usando el agregado
  Convenio sin declarar el contexto Gestión de Fondos (detectado por la
  Skill 2, regla A6; ver `evidence/audit-run-1.md`).
- **Artefacto:** `docs/specs/sdd/domain-model.yaml`.

**Caso borde: invariante de tope entre agregados**

- **Técnica:** razonamiento extendido.
- **Prompt (resumen):** "El tope vive en Convenio y el gasto en Gasto.
  Compara tres alternativas para impedir sobre-ejecución concurrente:
  agregado grande, servicio de dominio, contador ejecutado con bloqueo
  optimista. Riesgos de cada una."
- **Decisión:** contador ejecutado por rubro en Convenio + bloqueo
  optimista, verificado por NFR-11.
- **Artefacto:** `decision_diseno` del agregado Convenio; escenario de
  NFR-11 en `nfr_resiliencia.feature`.

**Skill 1 (ddd-bdd-impact)**

- **Prompt (resumen):** "Escribe un script determinista que, dado un
  agregado, término o contexto, liste invariantes, requisitos y escenarios
  afectados. Las coincidencias por texto deben marcarse como candidatos
  que requieren revisión manual."
- **Lección (D4):** la búsqueda léxica produce falsos positivos
  ("convenio" aparece en contextos ajenos); por eso el script separa
  etiquetas exactas de coincidencias por texto.
- **Artefacto:** `.claude/skills/ddd-bdd-impact/`.

### Juan David Vásquez Pinzón — requisitos funcionales (SDD) y escenarios Gherkin

**PL-02 — Reglas de negocio (one-shot)**

- **Técnica:** ejemplo narrativo (one-shot).
- **Prompt (resumen):** "Ejemplo: 'la tesorera recibe una factura de
  $2.500.000 para materiales, pero el rubro solo tiene $2.100.000'.
  A partir de ese caso, enumera las reglas de negocio que FinancIA debe
  imponer al confirmar un gasto."
- **Ambigüedad encontrada:** ¿advertir o bloquear? Se decidió bloquear
  (error `SOBRE_EJECUCION`).
- **Artefacto:** RF-07 y sus escenarios en `registro_gastos.feature`.

**Escenarios Gherkin**

- **Técnica:** rol con restricciones ("escenarios en español con
  `# language: es`; cada escenario etiquetado con su requisito, agregado
  y contexto; umbrales numéricos textuales, no placeholders").
- **Verificación:** cada escenario pasó la auditoría A1–A9; los tres
  escenarios representativos del informe se conservaron literalmente.
- **Artefacto:** `docs/specs/features/*.feature` (42 escenarios en 10
  archivos).

**Ambigüedades resueltas en los escenarios**

- "Gasto válido" se separó en tres reglas: saldo y vigencia (RF-07),
  condiciones del convenio (RF-08) y tope administrativo (RF-15).
- "Fecha del gasto" se definió como la fecha del soporte.

### Diego Fernando Betancourt Cruz — NFR, RTM y Skill 2

**PL-05 — NFR cuantitativos**

- **Técnica:** cadena de razonamiento.
- **Prompt (resumen):** "Deriva los umbrales de los NFR desde SUP-01
  (50 ESAL, 20 RPS API, 2 RPS asistente). Justifica cada número y exprésalo
  con P95 y P99. Muestra el razonamiento antes del número."
- **Artefacto:** `docs/specs/sdd/requirements.yaml` (NFR-01 a NFR-11).

**Skill 2 (rtm-audit) y defecto D3**

- **Prompt (resumen):** "Escribe un auditor determinista con las reglas
  A1–A9. La A8 debe verificar que cada umbral del NFR aparezca en algún
  escenario, no solo que el NFR tenga un número."
- **Defecto encontrado (D3):** la primera versión de A8 solo exigía "un
  número"; la mutación M2 (P95 300→500 ms) pasó sin error. Se endureció la
  regla (los escenarios deben cubrir todos los umbrales) y se repitió la
  mutación: detectada.
- **Artefacto:** `.claude/skills/rtm-audit/` y
  `evidence/regresion-auditor.md`.

**PL-06 — Cambio de alcance (RF-15)**

- Se propagó con la Skill 1: invariante INV-CON-04, término
  "Gastos administrativos" en el glosario, requisito RF-15 y escenario en
  `registro_gastos.feature`. El estado intermedio (requisito sin escenario
  y término sin definir) fue detectado por A2 y A7.
- **Artefacto:** `evidence/cambio-gastos-admin.md`.

---

## 5. Plantilla de sesión

Cada integrante copia esta plantilla al registrar una nueva sesión:

```markdown
**PL-NN — [Objetivo de la sesión]**

- **Fecha:** [AAAA-MM-DD]
- **Autor:** [nombre]
- **Técnica:** [contexto anclado | rol con restricciones | one-shot |
  cadena de razonamiento | razonamiento extendido]
- **Prompt:**
  > [prompt textual usado, entre comillas si fue hablado]
- **Respuesta / observaciones:** [qué produjo, qué falló o quedó ambiguo]
- **Refinamiento:** [cómo se corrigió o aclaró]
- **Verificación:** [cómo se validó: auditor, conteos, revisión humana]
- **Artefacto:** [archivo(s) generado(s) o modificado(s)]
```
