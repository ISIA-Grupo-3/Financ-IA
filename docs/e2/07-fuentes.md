# Fuentes y anexos

## Fuentes de verdad, en orden de precedencia

1. `.specify/memory/constitution.md`, versión 1.1.0 (principios I a VI y reglas E2-01 a E2-05).
2. `docs/specs/sdd/domain-model.yaml` (contextos, agregados, invariantes INV-xxx y glosario) y `docs/specs/sdd/requirements.yaml` (RF-01 a RF-15 y NFR-01 a NFR-11).
3. `specs/007-prototipo-financia/`: `plan.md`, `data-model.md`, `research.md`, `tasks.md`, `quickstart.md`, `spec.md` y `contracts/` (`openapi.yaml`, `mcp-tools.md`, `eventos.md`).
4. `docs/e2/DECISIONES.md` (AD-01 a AD-07).
5. `docs/specs/features/*.feature` (diez archivos, 42 escenarios etiquetados con RF, NFR, `@agg:` y `@bc:`).

## Evidencia y trazabilidad

- `evidence/e2/`: 28 archivos de mediciones, pruebas, registros de llamadas al LLM, matriz BDD y PDF de C9.
- `docs/specs/prompt-logbook-2.md`: bitácora de sesiones PL-01 a PL-13.
- `docs/specs/rtm.csv` y `docs/specs/rtm.md`: matriz de trazabilidad regenerada por `rtm-audit`.
- `skills/arch-guard/` (`SKILL.md`, `scripts/arch_guard.py`, `REVISION.md`) y `skills/bdd-pytest-sync/` (`SKILL.md`, `scripts/bdd_pytest_sync.py`, `REVISION.md`).
- `.claude/skills/rtm-audit/` y `.claude/skills/ddd-bdd-impact/`.
- Historial de git de la rama `entregable-2`, desde `6ad70db` hasta `841753d`.

## Referencias técnicas

- RFC 9457, *Problem Details for HTTP APIs*, formato de los errores de la API y del MCP.
- Especificación OpenAPI 3.1, formato de `openapi.yaml`.
- Mermaid, sintaxis de los diagramas de secuencia, ER y de flujo de `docs/e2/assets/*.mmd`.
- mermaid.ink, servicio usado para renderizar las figuras cuando no hay Node.js (`npx @mermaid-js/mermaid-cli`).

## Anexo A. Verificaciones de la sesión del 7 de diciembre de 2026

### A.1 Historial reciente

```text
841753d feat(medicion): cerrar NFR-01 con 20 RPS durante 10 minutos
9492072 feat(medicion): medir NFR con carga, concurrencia y fallos LLM (C12)
9b142c4 feat(skills): anadir bdd-pytest-sync y cobertura Must de escenarios
eb66084 feat(arch): agregar skill arch-guard y cerrar brechas B2/B3/B5/B6
6210761 feat(informes): PDF inmutable del donante y pantallas mínimas C9
a57ffd6 feat(mcp): exponer cinco herramientas y flujo de agente que solo propone
3f461f5 feat(modelo): actualizar modelo a gemini-3.5-flash-lite en documentación y pruebas
cabfa11 feat(normativa): RAG versionado con citas verificables y SinFundamento
b8f3c17 feat(asistencia-ia): extraccion Gemini y propuesta sin confirmar
5e0b86f feat(api): implementar casos de uso centrales C5
ba5dbc4 feat(domain): implementar modelo DDD y persistencia de los seis contextos
f3da4cf feat(e2): esqueleto ejecutable con API, MCP y stack Docker
b5b3f66 docs(e2): planificar prototipo FinancIA y contratos del Entregable 2
6b3a0f7 docs(e2): elevar constitucion a 1.1.0 y especificar prototipo 007
6ad70db Entregable 1: especificación SDD/BDD de FinancIA
```

El árbol de trabajo estaba limpio antes de empezar (`git status --short` sin salida).

### A.2 Pruebas

```text
pytest -q
113 passed, 1 skipped, 1 warning in 34.53s
SKIPPED [1] tests\integration\test_c6_llm_real.py:48: Prueba real desactivada: requiere RUN_LLM_TESTS=1 y GEMINI_API_KEY con cuota.
```

### A.3 Auditorías

- `arch_guard.py`: 0 violaciones en B1 a B6, código de salida 0. Salida completa en `05-construccion.md`, apartado 5.2.1.
- `bdd_pytest_sync.py --strict`: 24 de 24 escenarios Must con prueba directa, código de salida 0. Salida completa en `05-construccion.md`, apartado 5.2.2.
- `rtm_audit.py` (sin `--write`, para no modificar la matriz):

```text
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
EXIT=0
```

### A.4 Arranque del stack

```text
docker compose up -d --build        → código 0; db, api, mcp y web en estado healthy
GET http://localhost:8000/health    → {"estado":"ok"}
GET http://localhost:8000/ready     → {"estado":"listo","baseDatos":"ok","pgvector":"ok"}
GET http://localhost:8080/          → 200
.venv\Scripts\python.exe scripts\seed.py → código 0
  organizacion_id: 11111111-1111-1111-1111-111111111111
  donantes: 3 | convenios: 5 | rubros: 8 | gastos: 11
```

Los conteos del seed difieren de los que registró PL-04 (dos donantes, dos convenios, cuatro rubros y un gasto). La causa no se investigó.

## Anexo B. Figuras

| Figura | Archivo fuente | Archivo PNG | Sección |
| :-: | :--- | :--- | :--- |
| 1 | `assets/fig-01-contextos.mmd` | `assets/fig-01-contextos.png` | 3.1 |
| 2 | `assets/fig-02-contenedores.mmd` | `assets/fig-02-contenedores.png` | 3.2 |
| 3 | `assets/fig-03-er.mmd` | `assets/fig-03-er.png` | 4.1 |
| 4 | `assets/fig-04-secuencia-confirmacion.mmd` | `assets/fig-04-secuencia-confirmacion.png` | 4.6.1 |
| 5 | `assets/fig-05-secuencia-extraccion.mmd` | `assets/fig-05-secuencia-extraccion.png` | 4.6.2 |
| 6 | `assets/fig-06-secuencia-consulta.mmd` | `assets/fig-06-secuencia-consulta.png` | 4.6.3 |

Los PNG se obtuvieron de mermaid.ink en su resolución por defecto (1447 a 1904 píxeles de ancho según la figura) y se convirtieron a PNG con System.Drawing. Los `.mmd` son la fuente versionada.

## Anexo C. Entregables de la sesión

- `docs/e2/`: secciones `00` a `07`, `reporte.md` (concatenado), `reference.docx`, `CHECKLIST-MAQUETACION.md` y `assets/`.
- `scripts/build_reporte.py`: concatena, convierte y verifica el documento. Sus modos son el build, `--reference` y `--verificar`.
- `grupo-3-e2.docx` en la raíz del repositorio.
- `evidence/e2/c13-reporte.md`: salidas de la construcción y de la verificación.
- `docs/specs/prompt-logbook-2.md`: entrada PL-13.

No se generó ningún PDF en esta sesión. El PDF `evidence/e2/c9-informe-donante.pdf` procede de C9 y no se modificó. La exportación a `grupo-3-e2.pdf` la hace una persona siguiendo la checklist.
