# 1. Equipo y Roles

El Grupo 3 de ISIA 2026-II desarrolló FinancIA en dos entregables. La tabla identifica a los cuatro integrantes y el rol técnico que lideró en el Entregable 2. Los campos de nombre completo, correo institucional y usuario de GitHub se completarán por el equipo antes de la entrega.

| Integrante | Nombre completo | Correo institucional | Usuario de GitHub | Rol técnico que lideró en el E2 |
| :--- | :--- | :--- | :--- | :--- |
| Sebastián | | | | Arquitectura, agente y servidor MCP |
| Jonathan | | | | Modelo de datos, dominio en código y arch-guard |
| Juan David | | | | API, contratos y bdd-pytest-sync |
| Diego | | | | IA, RAG, observabilidad, mediciones e informe |

## 1.1 Áreas de cada integrante

- **Sebastián** dirigió la arquitectura del monolito modular (AD-01), la frontera de contextos y el agente que solo propone. Sus artefactos principales son `src/financia_mcp/`, la máquina de estados `src/financia/contexts/asistencia_ia/application/flujo.py` (AD-07) y las decisiones de `docs/e2/DECISIONES.md`.
- **Jonathan** dirigió el modelo físico y el dominio. Sus artefactos son `specs/007-prototipo-financia/data-model.md`, los agregados de `src/financia/contexts/*/domain` y la Skill `skills/arch-guard`.
- **Juan David** dirigió la API y los contratos (E2-02). Sus artefactos son `specs/007-prototipo-financia/contracts/`, `src/financia/api/` y la Skill `skills/bdd-pytest-sync`.
- **Diego** dirigió la parte de IA: extracción con Gemini, RAG normativo, observabilidad, mediciones NFR y este informe. Sus artefactos son `src/financia/contexts/asistencia_ia/`, `src/financia/contexts/asesoria_normativa/`, `src/financia/shared/observability/`, `scripts/load_test.py` y `docs/e2/`.

## 1.2 Nota sobre la atribución en el historial

Los 14 commits del Entregable 2 (desde `6b3a0f7` hasta `841753d`) tienen como autor de git a `DiegoPhd`, incluidos los que tocan dominio y API. El historial no permite, por tanto, comprobar quién escribió cada parte. La asignación de roles de esta sección procede de la organización del grupo y no del historial de git. La bitácora `docs/specs/prompt-logbook-2.md` registra el trabajo por sesión, pero no por integrante.
