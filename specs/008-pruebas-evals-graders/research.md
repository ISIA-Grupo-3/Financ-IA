# Research — Spec 008: Pruebas de software y evals del proceso asistido por IA

**Fecha**: 2026-12-15 · **Spec**: [spec.md](spec.md) · **Plan**: [plan.md](plan.md)

Investigación de Fase 0 del comando `/speckit.plan`. Cada decisión registra
qué se eligió, por qué y qué se descartó. No quedan `NEEDS CLARIFICATION`.

## D1. Formato del Golden Dataset

- **Decision**: una tarea = un archivo YAML en `evals/golden/<categoría>/T-xx.yaml`,
  con esquema de referencia en `evals/golden/_schema.yaml` y validación automática.
- **Rationale**: YAML es el formato de toda la especificación del proyecto
  (`requirements.yaml`, `domain-model.yaml`); un archivo por tarea permite
  diffs atómicos por tarea y que el validador cite archivo y línea exactos.
- **Alternativas descartadas**: un único `tasks.yaml` monolítico (diffs ruidosos,
  conflictos); JSON (menos legible para criterios en español); CSV (no soporta
  criterios estructurados); Markdown (no validable sin parser ad-hoc).

## D2. Motor del LLM-as-a-Judge

- **Decision**: puerto propio del juez en `evals/graders/adaptador_juez.py` con
  dos adaptadores, replicando el patrón `LLMProvider` del prototipo:
  - **Real**: `google-genai` con salida JSON validada contra el esquema de la
    rúbrica; un reintento con instrucción de corrección (mismo patrón del
    `GeminiProvider` existente).
  - **Simulado**: determinista, basado en las heurísticas de
    `heuristica_pruebas.py` + proxies estáticos de calidad (longitud de
    funciones, densidad de aserciones, complejidad), mapeados a la misma
    escala de la rúbrica.
- **Rationale**: el usuario decidió reutilizar el patrón del adaptador del
  proyecto; así el pipeline corre sin `GEMINI_API_KEY` (EV-11) y la rúbrica es
  idéntica en ambos modos. El confinamiento del SDK replica la regla B3 de
  `arch-guard`: `google-genai` solo en el módulo adaptador.
- **Alternativas descartadas**: llamar al `LLMProvider` del producto (acopla
  los evals al dominio y violaría fronteras); juez = agente orquestador (no es
  pipeline automatizado ejecutable por el equipo); OpenAI/Anthropic (dependencia
  nueva innecesaria).

## D3. Herramienta de cobertura y alcance de la medición

- **Decision**: `pytest-cov`/`coverage` con configuración explícita del `source`
  limitado a `src/financia/contexts/*/domain`, `src/financia/contexts/*/application`
  y `src/financia_mcp` (excluyendo `__main__` y adaptadores de transporte), con
  umbral `fail_under = 80` sobre cobertura de líneas.
- **Rationale**: el usuario definió "lógica de negocio" = capas domain +
  application + lógica de negocio del MCP; `coverage` permite filtrar por paquete
  y fallar el comando si el umbral no se alcanza (EV-01 verificable en CI).
- **Alternativas descartadas**: cobertura global de `src/` (diluye la meta con
  routers y ORM); `mutmut` como métrica principal (caro; se usa solo como
  verificación puntual de invariantes en la US1).

## D4. Composición del grader determinista

- **Decision**: `grader_determinista.py` orquesta verificadores existentes y
  nuevos, cada uno con veredicto Pass/Fail y salida adjunta:
  1. **Compilación**: `python -m compileall src/ evals/`.
  2. **Linters**: `ruff check` y `mypy` (config ya versionada en `pyproject.toml`).
  3. **Arquitectura por capas**: invoca `skills/arch-guard/scripts/arch_guard.py`
     (reglas B1–B6, ya existente y determinista).
  4. **Pruebas**: `pytest -q` con marcadores `rf()/nfr()`; además
     `bdd-pytest-sync --strict` (todo escenario Must con prueba, E2-04).
  5. **Esquemas/contratos**: validación del contrato OpenAPI
     (`specs/007-prototipo-financia/contracts/openapi.yaml`) contra las rutas
     del código y de las 5 herramientas MCP contra `contracts/mcp-tools.md`
     (lo ya verifica arch-guard B5) + validación del esquema YAML del dataset.
  6. **Trazabilidad**: ninguna prueba sin `rf()/nfr()` válido (EV-02).
- **Rationale**: reutilizar los verificadores existentes cumple el principio V
  (verificación externa, determinista, ya auditada) y reduce código nuevo.
- **Alternativas descartadas**: duplicar las reglas B1–B6 dentro de evals
  (deriva entre verificadores); usar solo ruff+pytest (dejaría fuera
  arquitectura y contratos, exigidos explícitamente por el curso).

## D5. Detección de pruebas engañosas (input común a los dos graders)

- **Decision**: `heuristica_pruebas.py` con análisis AST determinista:
  aserciones vacías o triviales (`assert True`, `assert x is not None` como
  única aserción), mocks que sustituyen la unidad bajo prueba, pruebas sin
  aserciones, `assert` dentro de `try/except` que traga fallos, y pruebas que
  afirman sobre el mock y no sobre el resultado.
- **Rationale**: el curso exige detectar "mocks triviales o aserciones vacías";
  un detector determinista sirve de base factual para el juez (que agrega
  matiz de rúbrica) y opera igual en modo simulado.
- **Alternativas descartadas**: dejar la detección solo al LLM (no
  reproducible sin clave); cobertura de mutación completa (costo alto).

## D6. Comando único y códigos de salida (EV-11, EV-12)

- **Decision**: `python evals/run_pipeline.py [--tarea ID | --dataset] [--juez real|simulado|auto]`
  con códigos de salida contractuales: 0 = todos Pass; 1 = al menos un Fail;
  2 = error de ejecución (grader que no puede correr). `--juez auto` usa real si
  hay `GEMINI_API_KEY`, si no simulado.
- **Rationale**: un solo comando exigido por EV-11; exit ≠ 0 permite bloquear
  integración en git hooks/CI (EV-12); distinguir Fail (1) de "no pude
  verificar" (2) evita el Pass por omisión prohibido por EV-07.
- **Alternativas descartadas**: Makefile con múltiples targets (no es "un solo
  comando" portable en Windows, donde el equipo usa PowerShell); salida solo
  por reporte sin exit code (no automatizable).

## D7. Calibración humano vs. juez (EV-09)

- **Decision**: muestra de ≥ 10 artefactos (buenos y malos, incluyendo los de
  control) revisados por el equipo humano con la misma rúbrica; los veredictos
  se registran en `evals/calibracion/muestra.csv` y
  `calibracion_juez.py` calcula la matriz de acuerdo (coincidencia exacta por
  dimensión y acuerdo Pass/Fail), con umbral de acuerdo mínimo definido en la
  rúbrica. El documento `calibracion.md` queda versionado con fecha y
  participantes.
- **Rationale**: el curso exige "calibrado frente a revisiones humanas del
  equipo"; una muestra acotada es viable en el tiempo del entregable y la
  matriz es evidencia cuantitativa para el informe (sección 3).
- **Alternativas descartadas**: calibrar las 20 tareas completas (inviable en
  el calendario; el spec ya lo asume); calibración solo cualitativa (sin
  evidencia cuantitativa exigida por el curso).

## D8. Artefactos de control para validar los graders

- **Decision**: dos tareas de control dentro del dataset: `T-CTRL-01` (artefacto
  bueno: Patch esperado Pass en ambos graders) y `T-CTRL-02` (artefacto con
  prueba engañosa: aserciones vacías, esperado Fail). El pipeline las ejecuta
  en la verificación de sí mismo y sus veredictos son parte del reporte.
- **Rationale**: "Independent Test" de la US3 del spec; valida el pipeline de
  extremo a extremo sin depender de tareas reales.
- **Alternativas descartadas**: validar solo con tareas reales (un Fail real
  no distingue defecto del artefacto de defecto del grader).

## D9. Dónde corren las pruebas y el pipeline

- **Decision**: host con `uv` (`.venv`) como vía principal — igual que el
  equipo corrió la suite de E2 (`python -m pytest -q`) — y los servicios Docker
  existentes solo para las pruebas de integración que necesitan PostgreSQL.
  `requirements-dev.txt` agrega `pytest-cov` y `coverage`; el README del
  Entregable 3 documentará los comandos exactos.
- **Rationale**: el pipeline de graders opera sobre el árbol del repositorio
  (análisis estático + pytest); levantar contenedores por artefacto sería
  prohibitivo. Las pruebas de integración existentes ya saben arrancar contra
  la base de Compose.
- **Alternativas descartadas**: todo dentro de una imagen Docker nueva de
  evals (complejidad extra sin beneficio para estática); solo Docker (rompe
  "un solo comando" en el flujo diario del equipo).

## D10. Mediciones NFR de la Entrega 1 (EV-04)

- **Decision**: no se reescriben los scripts de E2 (`scripts/load_test.py`,
  `assistant_latency.py`, etc.): se versiona un orquestador que los ejecuta y
  archiva su salida con fecha y comando en `evidence/e3/`, y la suite nueva
  incluye las verificaciones de NFR-08/NFR-09 que faltan como pruebas.
- **Rationale**: E2-05 exige medición reproducible; los scripts ya existen y
  están auditados.
- **Alternativas descartadas**: re-medir todo con herramientas nuevas
  (duplicación); declarar los NFR cumplidos con la evidencia de E2 sin
  re-ejecutar (la evidencia debe corresponder a la rama `entregable-3`).

## Referencias consultadas

- `pyproject.toml` — marcadores pytest `rf()/nfr()`, config de ruff y mypy.
- `skills/arch-guard/SKILL.md` — reglas B1–B6 y excepciones B6.
- `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py` — emparejamiento
  escenario↔prueba, `--strict` para cobertura Must.
- `src/financia/contexts/asistencia_ia/infrastructure/gemini_provider.py` —
  patrón de adaptador real con salida JSON validada y reintento.
- `scripts/` — mediciones NFR de E2 (k6/load, latencia asistente, concurrencia).
- `README.md` (E2) — forma de ejecutar la suite en host y Docker.
- `docs/specs/README.md` — reglas del proyecto (rtm-audit, ddd-bdd-impact).
