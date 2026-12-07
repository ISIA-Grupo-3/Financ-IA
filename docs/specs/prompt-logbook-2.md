# Prompt Logbook — Entregable 2

Bitácora de sesiones de desarrollo asistido con IA para el Entregable 2 de
FinancIA (ISIA 2026-II, Grupo 3). Registra la técnica, el prompt resumido, lo
que falló o quedó ambiguo, el refinamiento, la verificación y el artefacto de
cada sesión.

**Regla del proyecto (constitución 1.1.0):** el 100 % del código y de las
configuraciones se genera con IA y se revisa humanamente; toda salida se valida
con un verificador determinista externo y el resultado real se guarda en
`evidence/e2/`.

---

## 1. Resumen de iteraciones

| # | Objetivo | Qué falló o quedó ambiguo | Refinamiento | Resultado |
| :--- | :--- | :--- | :--- | :--- |
| PL-01 | Gobernanza E2 y especificación del prototipo 007 | Faltaban `specs/007-prototipo-financia/*` y `docs/e2/DECISIONES.md`; el borde RAG en 0,75 era ambiguo entre "por debajo" y "supera" | Se derivó el spec solo del SDD y se aplicó la fuente de verdad: INV-NOR-01 exige superar 0,75 | Constitución 1.1.0 y `specs/007-prototipo-financia/spec.md` con 15/15 RF y 11/11 NFR |

## 2. Sesiones

### Sesión IA — gobernanza del Entregable 2 y especificación 007

**PL-01 — Gobernanza E2 y especificación del prototipo**

- **Fecha:** 2026-12-06
- **Autor:** Equipo FinancIA (sesión asistida por IA)
- **Técnica:** contexto anclado en documentos + rol con restricciones.
- **Prompt (resumen):**
  > "Sube la constitución a 1.1.0 y añade cinco reglas sin renumerar los seis
  > principios: generación con IA y evidencia en `evidence/e2/`, contratos
  > primero, fronteras entre contextos y acceso solo por MCP, pruebas
  > trazables a RF/NFR y medición reproducible de NFR. Luego ejecuta
  > `/speckit.specify` para el prototipo funcional de FinancIA: implementa y
  > traza RF-01..RF-15 y NFR-01..NFR-11 sin crear requisitos nuevos, con los
  > actores, historias, fuera de alcance, supuestos y restricciones dados."
- **Qué falló o quedó ambiguo:** el repositorio solo contenía el Entregable 1;
  no existían `specs/007-prototipo-financia/plan.md`, `data-model.md`,
  `contracts/` ni `tasks.md`, ni `docs/e2/DECISIONES.md`. Además, el umbral RAG
  de 0,75 tenía dos lecturas: "por debajo es SinFundamento" (implica ≥ 0,75
  fundamenta) e INV-NOR-01 "si ningún fragmento supera 0,75" (implica > 0,75).
- **Refinamiento:** se respetó el orden de fuente de verdad y se aplicó
  INV-NOR-01: un Fragmento fundamenta solo si su puntaje supera 0,75; el borde
  exacto 0,75 se documentó como caso límite. No se inventaron endpoints,
  tablas ni umbrales: el spec se limita a los RF/NFR, agregados, invariantes y
  glosario versionados.
- **Verificación:** `rtm-audit` sin `--write` → 0 errores, 15 RF + 11 NFR, 42
  escenarios, cobertura 100 %. Script de contraste contra los YAML → RF 15/15,
  NFR 11/11, INV 12/12, sin identificadores inventados y 0 marcadores de
  aclaración. `git diff --name-only -- docs/specs/sdd docs/specs/features` →
  vacío.
- **Artefacto:** `.specify/memory/constitution.md` (1.1.0),
  `specs/007-prototipo-financia/spec.md`,
  `specs/007-prototipo-financia/checklists/requirements.md` y
  `docs/specs/prompt-logbook-2.md`.

---

## 3. Plantilla de sesión

Cada integrante copia esta plantilla al registrar una nueva sesión:

```markdown
**PL-NN — [Objetivo de la sesión]**

- **Fecha:** [AAAA-MM-DD]
- **Autor:** [nombre]
- **Técnica:** [contexto anclado | rol con restricciones | one-shot |
  cadena de razonamiento | razonamiento extendido]
- **Prompt:**
  > [prompt textual usado, entre comillas si fue hablado]
- **Qué falló o quedó ambiguo:** [defecto, hueco o contradicción]
- **Refinamiento:** [cómo se corrigió o aclaró]
- **Verificación:** [comando real y resultado; evidencia en evidence/e2/]
- **Artefacto:** [archivo(s) generado(s) o modificado(s)]
```
