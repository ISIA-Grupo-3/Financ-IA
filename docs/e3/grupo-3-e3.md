**FinancIA — Informe Técnico Consolidado, Entregable 3**

**Curso:** ISIA 2026-II · **Grupo:** 3 (ISIA-Grupo-3) · **Rama:** `entregable-3`
**Integrantes:** Sebastian Ortiz Gonzalez, Juan David Vásquez Pinzón,
Jonathan David Moncaleano Angel, Diego Fernando Betancourt Cruz

---

# 1. Equipo y roles

| Integrante | Correo | Componente liderado | Roles en el Entregable 3 |
| :--- | :--- | :--- | :--- |
| Sebastian Ortiz Gonzalez | seortizg@unal.edu.co | Dominio GestionFondos/EjecucionGastos (invariantes, agregados) | Verificador de pruebas: suite, cobertura y trazabilidad BDD (spec 008). |
| Juan David Vásquez Pinzón | jvasquezp@unal.edu.co | API + AsistenciaIA (routers, casos de uso, LLM) | Diseñador del Golden Dataset y operador del pipeline de graders. |
| Jonathan David Moncaleano Angel | jomoncaleanoa@unal.edu.co | MCP + web (servidor de 5 herramientas, SPA React) | Calibrador humano del LLM-as-a-Judge y revisor de Skills (spec 010). |
| Diego Fernando Betancourt Cruz | betancourtdiego2001@gmail.com | Pruebas, evals y seguridad | Auditor de seguridad: modelado de amenazas, batería negativa y endurecimiento (spec 009). |

**Modo de trabajo.** El 100 % del código y las configuraciones de este
entregable se generó con agentes de IA y fue revisado por una persona antes
de integrarse (regla E2-01 de la constitución del proyecto,
`.specify/memory/constitution.md`). El flujo de trabajo por punto fue el
mismo: el equipo redacta el encargo y las restricciones, un **orquestador de
agentes** (OpenCode, con GLM 5.3 y DeepSeek V4.1 Flash como modelos)
ejecuta el flujo spec-kit `specify → plan → tasks → implement` con
auto-revisión en cada gate, y el equipo audita el resultado antes del
commit. Cada sesión queda registrada en la bitácora de prompts
(`docs/specs/prompt-logbook-2.md`, sesiones PL-15 a PL-18) con técnica,
prompt, qué falló, refinamiento, verificación y artefactos.

**División de responsabilidades.** El equipo define la especificación y los
umbrales (la fuente de verdad son los YAML versionados del SDD), audita lo
que produce la IA, calibra a los jueces automáticos y decide la
integración. Los roles funcionales del Entregable 3, independientes de la
persona que los ejerce, fueron:

- **Verificador de pruebas**: suite, cobertura y trazabilidad BDD (spec 008).
- **Diseñador del Golden Dataset**: 20 tareas de ingeniería con criterios
  de aceptación exactos.
- **Operador del pipeline de graders**: corridas oficiales, reportes y
  política de integración (EV-12).
- **Calibrador humano del LLM-as-a-Judge**: muestra de 10 artefactos y
  matriz de acuerdo (EV-09).
- **Auditor de seguridad**: modelado de amenazas, batería negativa y
  endurecimiento (spec 009).
- **Revisor de Skills**: control permanente sobre la IA (spec 010).

# 2. Resumen de evolución y estado final

## 2.1 El sistema bajo prueba

FinancIA es una plataforma para que una ESAL colombiana ejecute fondos
restringidos (régimen tributario especial) con trazabilidad: registra
Donantes y Convenios con Rubros y Topes, recibe Soportes, propone una
extracción e imputación con IA, exige Confirmación humana, bloquea la
sobre-ejecución, deja una bitácora de solo anexado y emite un Informe de
ejecución en PDF. La IA solo propone: no confirma, no escribe en la base y
no sustituye la decisión humana. Es un monolito modular de seis bounded
contexts sobre FastAPI, PostgreSQL 16 + pgvector, React 18/Vite y un
servidor MCP propio con cinco herramientas:

| Bounded context | Responsabilidad |
| :--- | :--- |
| **GestionFondos** | Donante, Convenio, Rubro, Topes, Saldo disponible y límite administrativo. |
| **EjecucionGastos** | Gasto, Soporte, Imputación, Confirmación, anulación y bloqueo de sobre-ejecución. |
| **AsistenciaIA** | Extracción del Soporte, Propuesta de imputación, Confianza por campo. |
| **AsesoriaNormativa** | Corpus versionado, Fragmentos, recuperación RAG, Citas verificables, SinFundamento. |
| **RendicionCuentas** | Informe de ejecución por Convenio y fecha de corte, PDF inmutable. |
| **IdentidadAuditoria** | Organización, usuario y bitácora de solo anexado (RF-13). |

## 2.2 Evolución por entregable

| Entregable | Qué se construyó | Evidencia clave |
| :--- | :--- | :--- |
| **E1** — Especificación SDD/BDD | 6 contexts, 8 agregados con invariantes `INV-xxx`, 15 RF + 11 NFR, 42 escenarios Gherkin etiquetados, RTM generada desde etiquetas; Skills `rtm-audit` (reglas A1–A9) y `ddd-bdd-impact`. | `docs/specs/sdd/`, `docs/specs/rtm.md` |
| **E2** — Prototipo funcional | Monolito modular FastAPI + PostgreSQL 16/pgvector + React + MCP (5 herramientas); 116 pruebas; Skills `arch-guard` (B1–B6) y `bdd-pytest-sync` (E2-04); NFR-01/02/06/11 medidos con carga real; README reproducible verificado en clon limpio. | `specs/007-prototipo-financia/`, `evidence/e2/` |
| **E3 punto 2** — Pruebas y evals (spec 008) | Suite ampliada a 169 pruebas, cobertura 85,73 % → 92,35 %; Golden Dataset de 20 tareas + 2 controles; pipeline con grader determinista + LLM-as-a-Judge calibrado (acuerdo 1,00); NFR-01..04/06/11 medidos en modo simulado. | `specs/008-pruebas-evals-graders/`, `evidence/e3/` |
| **E3 punto 3** — Seguridad (spec 009) | Modelado STRIDE/OWASP con 4 vectores y matriz por endpoint; 20 pruebas negativas con marcador `seg()`; endurecimiento real de `deps.py` (membresía y rol contra el registro); auditoría de dependencias integrada al grader; CVE de pytest corregido; suite a 189 pruebas, 92,54 %. | `specs/009-seguridad-codigo-ia/`, `evidence/e3/seguridad-*.md` |
| **E3 punto 4** — Control sobre la IA (spec 010) | Skills `test-quality-guard` y `seg-code-audit` que reutilizan la infraestructura de 008/009 e integran el grader (10 verificaciones de repo); informe de revisión humana con 13 casos reales. | `specs/010-skills-revision-humana/`, `docs/e3/informe-revision-humana.md` |

## 2.3 Estado final (rama `entregable-3`)

- **Suite:** 189 pruebas en verde (unit, integration, contract, security,
  concurrency, resilience), cobertura de líneas **92,54 %** sobre la lógica
  de negocio (domain + application de los seis contexts + `financia_mcp`),
  umbral EV-01 de 80 % con `--cov-fail-under`.
- **Trazabilidad:** 24/24 escenarios `Must` con prueba directa, 0 pruebas
  huérfanas (`bdd-pytest-sync --strict`); RTM con 42 filas y 0 errores de
  auditoría (`rtm-audit --write`).
- **Pipeline de evals:** 20 tareas + 2 controles; tasa de aprobación del
  equipo 18/18 = 1,00 en ambos graders; control engañoso T-CTRL-02 detectado
  por diseño; reproducible con un solo comando y sin claves (EV-11).
- **Seguridad:** 20/20 pruebas negativas en verde contra el sistema
  endurecido; 26 dependencias verificadas, 0 CVEs (snapshot con fecha de
  corte 2026-12-15); 0 secretos versionados.
- **Calidad estática:** `ruff` limpio; `mypy` 0 errores en 159 archivos;
  `arch-guard` 0 violaciones (B1–B6).
- **Grader determinista de repo:** 10 verificaciones en Pass (compilación,
  ruff, mypy, arch-guard, auditoría de dependencias, `test-quality-guard`,
  `seg-code-audit`, pytest+cobertura, bdd-pytest-sync, validador de dataset).
- **Estructura exigida por el curso (checklist 5.2):** rama `entregable-3`;
  `tests/` (unit + integration + contract + security); `evals/` (golden,
  graders, rúbrica, reports, calibración); `skills/` (las 2 nuevas con su
  registro de revisión humana); README con instrucciones paso a paso de
  pruebas (§6, §13), seguridad (§14) y evals/skills (§13, §15).

# 3. Estrategia de pruebas y pipeline de evals

## 3.1 Pirámide de pruebas y cobertura

La suite del Entregable 3 hereda las 116 pruebas del E2 y añade 73 (53 del
spec 008 y 20 de seguridad del spec 009), organizadas por tipo en `tests/`:

| Tipo | Qué verifica |
| :--- | :--- |
| `unit/` | Invariantes de agregados (sobre-ejecución, vigencia, límite administrativo), objetos de valor (Dinero COP, NIT con dígito verificador, Confianza), casos de uso puros con dobles. |
| `integration/` | API real contra PostgreSQL vía ASGITransport: flujo del gasto, confirmación idempotente, anulación, RAG con corpus versionado, informes PDF. |
| `contract/` | Contrato OpenAPI y las 5 herramientas MCP con cliente real (streamable-http y stdio). |
| `security/` | 20 pruebas negativas con marcador `seg("SEG-xx")` (§4). |
| `concurrency/`, `resilience/` | NFR-11 (50 confirmaciones concurrentes sobre un rubro con saldo para 10: exactamente 10 aceptadas, 40 `SOBRE_EJECUCION`) y NFR-06 (reintentos 1/2/4 s y circuit breaker del LLM). |

**Cobertura (EV-01).** La meta del curso es ≥ 80 % sobre la lógica de
negocio; la línea base E2 era 85,73 % y el spec 008 la llevó a 92,35 %
atacando los paquetes débiles: `financia_mcp/cli.py` pasó de 0,00 % a
97,14 % y `tools/registrar_gasto.py` de 72,84 % a 93,83 %. Tras el
endurecimiento del spec 009 la cobertura es **92,54 %**
(`evidence/e3/cobertura-final.md`). La medición es un solo comando
reproducible que **falla** si el umbral se pierde (`--cov-fail-under=80`).

**Trazabilidad BDD (E2-04/EV-02/EV-03).** Toda prueba declara su requisito
con `@pytest.mark.rf("RF-xx")` / `nfr("NFR-xx")` / `seg("SEG-xx")` en
decorador, docstring o `pytestmark`; para acreditar un escenario concreto,
el docstring incluye la línea `Escenario: <título exacto>`. La Skill
`bdd-pytest-sync --strict` verifica el emparejamiento por análisis AST y
bloquea el commit si un escenario `Must` queda sin prueba directa o si una
prueba queda huérfana. Resultado: 24/24 Must con prueba directa, 0
huérfanas; la brecha restante (escenarios `Should`) se reporta sin bloquear
(`evidence/e3/brecha-bdd.md`).

## 3.2 Golden Dataset (EV-05, EV-06)

20 tareas de ingeniería real sobre el propio sistema + 2 controles, en las
4 categorías exigidas por el curso (`evals/golden/`):

| Categoría | Tareas | Ejemplo |
| :--- | :--- | :--- |
| Agregar una regla de negocio | 6 | T-rn-01: tope de rubro en cero; T-rn-05: umbral de relevancia estricto. |
| Corregir un defecto | 4 | T-def-02: saldo disponible invertido; T-def-04: anulación sin motivo. |
| Generar pruebas para casos borde | 4 | T-cb-01: límite administrativo exacto. |
| Refactorizar un módulo | 4 | T-ref-01: normalizar el cálculo de porcentaje administrativo. |

Cada tarea declara identificador, categoría, enunciado, contexto del
sistema afectado y **criterios de aceptación exactos verificables
automáticamente**; el validador (`evals/graders/validador_dataset.py`)
rechaza criterios ambiguos e identifica la tarea responsable. Los controles:
T-CTRL-01 (artefacto bueno, esperado Pass) y T-CTRL-02 (prueba
deliberadamente engañosa: aserciones vacías, mock que sustituye la unidad
bajo prueba, prueba sin aserciones; esperado Fail en ambos graders).

## 3.3 Pipeline de graders (EV-07..EV-12)

Un solo comando, `evals/run_pipeline.py --dataset` (o `--juego-control`
para validar el pipeline), evalúa cada artefacto generado por IA con **dos
tipos de juez**:

**1. Grader determinista** (`evals/graders/grader_determinista.py`). A
nivel de tarea ejecuta los criterios automatizables del dataset; a nivel de
repo (`--repo`) ejecuta 10 verificaciones:

| Verificación | Qué comprueba |
| :--- | :--- |
| `compilacion` | `compileall` de `src/` y `evals/`. |
| `linter_ruff` / `tipos_mypy` | Limpieza de estilo y 0 errores de tipado (159 archivos). |
| `arquitectura_capas_arch_guard` | Fronteras B1–B6 entre contexts, routers, SDK del LLM, MCP y contratos. |
| `audit_dependencias` | Anti-alucinación + CVEs (spec 009). |
| `calidad_pruebas_test_quality_guard` | Calidad de las pruebas IA (spec 010). |
| `auditoria_seguridad_seg_code_audit` | Seguridad del código IA (spec 010). |
| `pruebas_pytest_cobertura_80` | Suite completa con cobertura ≥ 80 %. |
| `cobertura_must_bdd_sync` | 24/24 escenarios Must con prueba directa. |
| `contratos_dataset_esquema` | OpenAPI/MCP y validación del Golden Dataset. |

Cada verificación produce Pass/Fail con su salida adjunta; un verificador
que no puede ejecutarse produce `error`, **nunca Pass por omisión** (EV-07).

**2. LLM-as-a-Judge** (`evals/graders/llm_judge.py`) con rúbrica explícita
versionada (`evals/graders/rubrica.yaml`, escala 1-5). Cuatro dimensiones
con justificación obligatoria por calificación:

| Dimensión | Peso | Qué juzga |
| :--- | :--- | :--- |
| `calidad_codigo` | 1,0 | Diseño, manejo de errores, ausencia de trampas. |
| `legibilidad` | 1,0 | Lenguaje ubicuo del glosario, funciones cortas. |
| `cobertura_casos_borde` | 1,0 | Límites exactos, negativos y vacíos exigidos por la tarea. |
| `pruebas_enganosas` | 2,0 | Mocks triviales, aserciones vacías; se alimenta del detector determinista. |

La política de decisión es determinista y está escrita en la rúbrica: Pass
solo si toda dimensión ≥ 4 y no hay engaño detectado; el puntaje más bajo
define el veredicto. El juez recibe el enunciado con criterios, el
artefacto candidato y la salida del detector de pruebas engañosas
(`evals/graders/heuristica_pruebas.py`, 6 patrones por análisis AST:
aserción vacía, aserción trivial, prueba sin aserciones, mock que sustituye
la unidad bajo prueba, afirmación sobre el mock y aserción tragada en
try/except). Sin `GEMINI_API_KEY` el juez degrada a modo simulado
determinista con la misma rúbrica (EV-11).

**Calibración humano vs. juez (EV-09).** Sobre una muestra de 10 artefactos
revisados por el equipo (`evals/calibracion/muestra.csv`), el acuerdo
Pass/Fail fue **1,00** (umbral ≥ 0,80; desacuerdo máximo aceptado 0,20). La
primera calibración quedó en 0,80 por falsos positivos del juez (§5.3);
tras acotar el contexto del juez al artefacto de la tarea, la segunda
corrida alcanzó 1,00 (`evals/calibracion/calibracion.md`). La calibración se
repite con cada cambio de versión de la rúbrica.

**Resultados de la corrida oficial** (`evidence/e3/corrida-dataset.md`,
2026-12-15, modo simulado): 20 tareas evaluadas, 19 PASS y 1 FAIL por
diseño (T-CTRL-02, el engaño detectado); **tasa de aprobación del equipo
1,00** (18/18); por dimensión: calidad 1,00, legibilidad 1,00, casos borde
1,00, pruebas engañosas 0,95 (el control Fall cuenta en el denominador).
Dos corridas consecutivas producen veredictos y calificaciones idénticos
(reproducibilidad EV-11). **Un veredicto Fail de cualquier grader bloquea
la integración del artefacto hasta su corrección o excepción documentada
(EV-12).**

## 3.4 Mediciones NFR (EV-04)

`scripts/medir_nfr_e3.py` mide las metas de la Entrega 1 con scripts
versionados y deja evidencia con fecha, comando y salida
(`evidence/e3/nfr-e3-resumen.md`):

| NFR | Meta | Resultado E3 (modo simulado) |
| :--- | :--- | :--- |
| NFR-01 | P95 ≤ 300 ms, P99 ≤ 800 ms a 20 RPS | P95 49,66 ms, P99 72,08 ms — cumple |
| NFR-02 | Asistente P95 ≤ 6.000 ms | P95 45,73 ms, P99 93,8 ms — cumple |
| NFR-03 | Extracción P95 ≤ 12.000 ms | P95 56,27 ms — cumple |
| NFR-04 | 5xx ≤ 0,5 % | 0,0 % — cumple |
| NFR-06, NFR-11 | Scripts versionados exit 0 | exit 0 — cumple |
| NFR-05/07/08/09/10 | — | **No medidos**, con razón documentada |

La regla E2-05 de la constitución prohíbe declarar cumplido un NFR sin
medición reproducible: los no medidos (disponibilidad mensual, RPO/RTO,
exactitud de extracción sobre un set etiquetado de 50 soportes,
fundamentación RAG sobre set de referencia, TLS operativo) se declaran como
tales con su razón.

# 4. Modelado de amenazas y seguridad

## 4.1 Modelado STRIDE/OWASP (SEG-01, SEG-02)

El modelado versionado (`specs/009-seguridad-codigo-ia/threat-model.md`)
identificó 4 vectores de ataque críticos reales para esta arquitectura y el
dominio de una ESAL colombiana con fondos restringidos, cada uno con
categoría STRIDE, entrada OWASP Top 10, endpoints/contextos afectados,
superficie de ataque concreta en el código y control mitigante, más una
matriz de exposición por endpoint mutante de la API y herramienta MCP:

| Vector | Amenaza (OWASP / STRIDE) | Superficie | Control |
| :--- | :--- | :--- | :--- |
| V1 | Control de acceso roto / escalamiento (A01, Spoofing/Elevation) | `deps.py::obtener_actor`, MCP | Membresía + estado + rol contra `identidad.usuarios`; 401 genérico |
| V2 | Inyección SQL, prompt y logs (A03, Tampering) | Rutas, filtros, RAG, cabeceras de correlación | ORM parametrizado; generación anclada a Fragmentos; `_id_seguro` |
| V3 | Exposición de secretos y datos (A02/A09, Information Disclosure) | `.env*`, logs, errores, evidencia LLM | `SecretStr`, comparación en tiempo constante, logs solo con metadatos |
| V4 | Dependencias alucinadas/vulnerables (A06, Supply Chain) | requirements | `scripts/auditar_dependencias.py` + snapshot con fecha de corte |

## 4.2 Batería de pruebas negativas y evidencia antes/después (SEG-04..SEG-06)

Batería de **20 pruebas negativas** generadas con agentes de IA en
`tests/security/`, ejecutables con un solo comando
(`pytest tests/security -m seg -q`), cada una declarando su vector y su
requisito con el marcador `seg("SEG-xx")`:

- **V1 (9 pruebas, `test_seg_v1_control_acceso.py`):** lectura cross-tenant
  (convenio, gasto, auditoría), confirmación cross-tenant, escalamiento
  `X-Rol: admin`, usuario de otra organización, agente con `X-Actor-Tipo:
  Humano`, agente con scope `gastos:write`, MCP `confirmar=true` y la
  mutación de regresión que retira el control de membresía y demuestra que
  la prueba cross-tenant fallaría (SEG-12).
- **V2 (4, `test_seg_v2_inyeccion.py`):** SQLi en path/query (ORM
  parametrizado, con doble vulnerable en fixture declarado «control
  relajado»), inyección de prompt directa e indirecta vía fragmento
  malicioso, y log injection en `X-Request-ID`/`Idempotency-Key`.
- **V3 (3, `test_seg_v3_secretos.py`):** secret-scanning del árbol
  versionado (6 formatos de credencial real), logs de acceso y evidencia
  LLM sin token ni datos personales, errores 401/403 sin eco; `.env`
  ignorado por git y `.env.example` solo placeholders.
- **V4 (2, `test_seg_v4_dependencias.py`):** requirements que resuelven a
  distribuciones reales (anti-alucinación) y sin CVEs según el modo
  disponible.
- **Parámetros (2, `test_seg_v5_parametros.py`):** `pageSize` desbordado
  acotado, `valor` negativo y `fechaSoporte` fuera de vigencia → errores
  4xx controlados sin fuga interna (SEG-07).

**Evidencia antes/después** (`evidence/e3/seguridad-antes.md` y
`seguridad-despues.md`): la corrida «antes», capturada contra el código sin
endurecer antes de aplicar el fix, muestra **6 ataques V1 triunfando**
(lectura y confirmación cross-tenant, rol por cabecera, usuario fantasma);
la corrida «después» contra el código endurecido muestra **20/20
bloqueados**. Los vectores mitigados por diseño (SQL parametrizado por ORM)
se demuestran contra dobles vulnerables en fixture, declarados
explícitamente como «control relajado», nunca como vulnerabilidad real.

## 4.3 Endurecimiento real y dependencias (SEG-08, SEG-10)

- **H-1 (membresía usuario↔organización):** `obtener_actor` validaba las
  cabeceras `X-Organizacion-Id`/`X-User-Id` sin consultar
  `identidad.usuarios`; cualquier usuario registrado podía leer y
  confirmar gastos de otra organización. El control corregido vive en el
  código de producción (`src/financia/api/deps.py`), no en fixtures:
  valida membresía, estado activo y rol registrado, con **401 genérico**
  que no revela cuál condición falló. La demostración documentada del README
  sigue operativa con las identidades sembradas.
- **H-2 (rol efectivo):** el rol se tomaba de la cabecera `X-Rol` sin
  contrastar el registro: un tesorero podía declararse `admin` y falsificar
  la autoría de la bitácora (RF-13). Ahora el rol efectivo se resuelve
  desde `Usuario.rol` y una cabecera que no coincide recibe 401. El agente
  MCP sigue sin poder escalar por ninguna vía (token de servicio, cabeceras
  o `confirmar=true`): la Confirmación es exclusiva de humanos
  (constitución III).
- **Dependencias:** la auditoría encontró **pytest 8.4.2** vulnerable
  (PYSEC-2026-1845 / CVE-2025-71176 / GHSA-6w46-j5rx-g56g); se actualizó a
  9.2.0 (y pytest-asyncio a 1.5.0) y la corrida oficial quedó sin hallazgos
  (26 paquetes, 0 CVEs, `evidence/e3/dependencias-audit.md`). Con red usa
  `pip-audit`; sin red, el snapshot versionado con fecha de corte; sin
  ninguna vía declara «no medido» y **falla** (nunca Pass por omisión).
- **Límite declarado:** la inyección de prompt se mide con el adaptador
  simulado determinista y un doble que obedece la instrucción; el modelo
  Gemini real no se invoca sin `GEMINI_API_KEY` y se declara «no medido»
  en la evidencia.

# 5. Construcción asistida por IA y revisión humana

## 5.1 El proceso: generación con IA bajo verificación determinista

Todo el Entregable 3 se produjo con el flujo spec-kit
`specify → plan → tasks → implement` ejecutado por un orquestador de
agentes, con auto-revisión en cada gate y aprobación humana por punto. La
constitución del proyecto fija las reglas no negociables: la especificación
es la fuente de verdad (los requisitos de proceso `EV-xx`, `SEG-xx` y
`SK-xx` no tocan los YAML del dominio ni la RTM), toda salida de IA se
valida con un verificador determinista externo al modelo que la generó
(principio V) y el commit solo se hace con 0 errores de auditoría. Los
gates de commit son automáticos y públicos en el README (§14.5, §15.4):
`rtm-audit --write` 0 errores, `arch-guard` 0 violaciones, suite en verde
con cobertura ≥ 80 %, `ruff`, `mypy`, `bdd-pytest-sync --strict` y el
grader `--repo` en PASS.

## 5.2 Skills de control sobre la IA (punto 4 del curso)

Dos Skills nuevas, distintas a las cuatro de E1/E2 (`rtm-audit`,
`ddd-bdd-impact`, `arch-guard`, `bdd-pytest-sync`), que **reutilizan** la
infraestructura construida en este entregable sin duplicar verificadores:

| Skill | Qué vigila | Comando único |
| :--- | :--- | :--- |
| `test-quality-guard` | Calidad de las **pruebas** generadas por IA con la rúbrica del spec 008, en tres dimensiones con veredicto Pass/Fail: `pruebas_enganosas` (reutiliza `heuristica_pruebas.py`; calificación 1-5), `trazabilidad_requisitos` (reutiliza el parsing de `bdd-pytest-sync`; política E2-04) y `casos_borde` (36,4 % del árbol con camino negativo, umbral 10 %). Las dimensiones subjetivas de la rúbrica siguen siendo del LLM-as-a-Judge: la Skill no las finge. | `.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py` |
| `seg-code-audit` | Seguridad del **código** generado por IA, orquestando tres verificaciones existentes: batería `tests/security` (spec 009), auditoría de dependencias (offline por defecto, snapshot determinista) y barrido de secretos del árbol versionado con los mismos 6 patrones de credencial que la regresión `test_seg_v3`. | `.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py` |

Ambas corren dentro del grader determinista como verificaciones del repo
(SK-11): un regreso de calidad de pruebas o de seguridad hace fallar el
veredicto REPO y bloquea la integración (SK-12). Cada Skill registra la
revisión humana de su primera versión en `REVISION.md`, con las decisiones
de alcance, los defectos encontrados y **mutaciones de regresión**: una
prueba engañosa y una prueba sin trazabilidad inyectadas hacen fallar a
`test-quality-guard`; un token AWS con formato real inyectado es detectado
por el barrido de `seg-code-audit` **y** por la regresión de la suite
(doble detección que acredita que Skill y regresión no divergen).

## 5.3 Informe de revisión humana: los casos reales

El informe completo, con la tabla defecto → dónde se detectó → quién/cómo
se corrigió → evidencia, está versionado en
`docs/e3/informe-revision-humana.md` (13 casos con fuente verificable).
Resumen por tipo:

**Defectos ocultos de la IA.** `mypy` nunca se había corrido sobre el
código IA del E2: al instrumentarlo para el grader aparecieron **19 errores
de tipado** y, tras re-resolver dependencias, **45** (el patrón
`responses` de fastapi en los routers y fechas `date` en el adaptador
simulado). El equipo los corrigió de raíz (anotación de `RESPUESTAS_ERROR`,
helpers de narrowing `exigir_usuario`/`_confirmacion_de`/`_anulacion_de`,
plugin `pydantic.mypy`, `CursorResult` para `rowcount`); hoy son 0 en 159
archivos y `mypy` es un gate permanente (PL-15).

**Pruebas falsas / falsos positivos de los verificadores.** El detector de
pruebas engañosas marcaba `pytest.raises` como «sin aserciones» (siendo
aserción legítima: el test falla si no se lanza) y exigía docstrings a
helpers privados `_x`; el LLM-as-a-Judge evaluaba archivos hermanos ajenos
al artefacto bajo juicio (T-cb-05), atribuyéndole contenido que no le
pertenecía. La calibración humana detectó ambos: el acuerdo subió de 0,80 a
**1,00** tras corregir el detector y acotar el contexto del juez al
artefacto (PL-15; `evals/calibracion/calibracion.md`). Un error de criterio
adicional: `-k diez_mb` no matcheaba ninguna prueba (exit 5), lo que habría
invalidado una medición NFR al creer que «pasó».

**Brechas de seguridad generadas por la IA.** H-1 (membresía cross-tenant)
y H-2 (rol por cabecera) en `deps.py` — código funcional del E2 con 116
pruebas en verde — fueron expuestos por la batería negativa (6 ataques
triunfando en la corrida «antes») y corregidos en producción (§4.3). La
auditoría de dependencias encontró el CVE de pytest 8.4.2. Además, el
endurecimiento rompió **36 pruebas de integración** que usaban identidades
no sembradas; el equipo creó `tests/identidad.py`
(`sembrar_identidad`) para que los helpers siembren identidades reales sin
debilitar el control (PL-16).

**Reproducibilidad.** Las mediciones E3 sobrescribieron evidencia
congelada del E2 (`evidence/e2/load-nfr01.json`), restaurada desde git con
las salidas redirigidas a `evidence/e3/`; el `shellHook` del flake NixOS
(`uv sync`) depuraba el venv en cada entrada de shell, corregido para
instalar ambos requirements (PL-15). Durante el spec 010, la primera
versión de `test-quality-guard` resolvía mal la raíz del repo y no
encontraba los módulos que reutiliza; se detectó en la primera ejecución y
quedó registrado en su `REVISION.md` (PL-17). Y durante el cierre del
punto 5, la propia IA versionó un token con formato de credencial real al
documentar una mutación: la regresión de secretos lo detectó en cuanto el
archivo pasó a estar rastreado por git y el grader quedó en FAIL hasta que
se corrigió — el control construido atrapó a quien lo construyó (caso 13;
PL-18).

## 5.4 La lección del patrón

Los 13 casos muestran tres cosas. (1) La IA genera código que **aparenta**
correcto: los defectos más graves vivían en código revisado y en verde
hasta que un ataque los expuso. (2) Los verificadores también se equivocan:
sus falsos positivos solo los encuentra la calibración humana, así que la
revisión es bidireccional — el humano audita a la IA **y a sus jueces**.
(3) La reproducibilidad es una cadena: mypy sin correr, un venv depurado o
un selector `-k` vacío habrían invalidado mediciones sin que nada
«fallara». La respuesta del equipo fue institucional: cada clase de defecto
quedó capturada en un control permanente — las dos Skills nuevas en el
grader, `mypy` como verificación, la calibración del juez con cada cambio de
rúbrica y la regla E2-05 de evidencia con fecha, comando y salida.

# 6. Balance final, limitaciones y lecciones

## 6.1 Balance

| Meta del curso (E3) | Estado | Evidencia |
| :--- | :--- | :--- |
| Suite con cobertura ≥ 80 % de la lógica de negocio | **Cumplido**: 189 pruebas, 92,54 % | `evidence/e3/cobertura-final.md` |
| Golden Dataset ≥ 20 tareas con criterios exactos | **Cumplido**: 20 + 2 controles, 4 categorías | `evals/golden/`, `evidence/e3/dataset-valido.md` |
| ≥ 2 tipos de graders, juez calibrado | **Cumplido**: determinista + LLM-as-a-Judge, acuerdo 1,00 | `evals/reports/`, `evals/calibracion/` |
| Modelado de amenazas ≥ 4 vectores | **Cumplido**: 4 vectores STRIDE/OWASP + matriz | `specs/009.../threat-model.md` |
| ≥ 15 pruebas negativas antes/después | **Cumplido**: 20 pruebas, antes/después versionado | `evidence/e3/seguridad-*.md` |
| ≥ 2 Skills nuevas + informe de revisión humana | **Cumplido**: `test-quality-guard`, `seg-code-audit`, 13 casos reales | `skills/`, `docs/e3/informe-revision-humana.md` |
| Checklist de estructura (rama, tests, evals, skills, README) | **Cumplido** | §2.3 y README §13–§15 |

## 6.2 Limitaciones

1. **NFR-05/07/08/09/10 no medidos** (disponibilidad, RPO/RTO, exactitud de
   extracción, fundamentación RAG, TLS): requieren ventanas operativas o
   sets etiquetados que no existen en el prototipo; se declaran con su razón
   (regla E2-05) en lugar de afirmar cumplimiento.
2. **Autenticación de prototipo:** confianza por cabeceras, sin JWT ni RLS;
   el endurecimiento valida membresía y rol contra los registros sembrados,
   que es lo que la arquitectura actual permite.
3. **Inyección de prompt real «no medido»:** la batería usa el adaptador
   simulado determinista; el modelo Gemini real no se invoca sin clave.
4. **Barrido de secretos por regex:** un secreto ofuscado o en formato no
   cubierto no se detecta (límite declarado de `seg-code-audit`).
5. **Calibración del juez sobre 10 artefactos:** muestra acotada por diseño
   (EV-09); se repite con cada cambio de rúbrica.
6. **Deuda heredada del E2** (documentada en `docs/e2/06-limitaciones.md`):
   extracción síncrona dentro del request, outbox sin despachador,
   confianza del modelo no calibrada contra un set etiquetado.

## 6.3 Lecciones

1. **La verificación determinista y externa es la única defensa honesta
   contra la complacencia.** Ninguna de las brechas serias (H-1/H-2, los 45
   errores de mypy) la habría encontrado una revisión de flujo feliz.
2. **Los jueces automáticos necesitan calibración humana tanto como el
   código la necesita.** El detector y el juez generaban falsos positivos
   que habrían desacreditado al pipeline; el acuerdo 0,80 → 1,00 fue
   trabajo humano.
3. **Reutilizar infraestructura multiplica el control.** Las dos Skills del
   punto 4 envolvieron el detector, la rúbrica, la batería y la auditoría ya
   construidas: dos comandos nuevos, cero verificadores duplicados.
4. **«No medido» es un resultado, no un fracaso.** Declarar los NFR sin
   medición con su razón mantiene el informe verificable; inventarlos lo
   habría destruido.
5. **La evidencia congelada se protege con proceso, no con memoria.** La
   sobrescritura de `evidence/e2/` se corrigió una vez y quedó como política
   de directorios separados por entregable.

# Fuentes

- Especificaciones: `specs/008-pruebas-evals-graders/`,
  `specs/009-seguridad-codigo-ia/`, `specs/010-skills-revision-humana/`.
- Evidencia: `evidence/e3/` (cobertura, dataset, corridas, calibración, NFR,
  seguridad antes/después, dependencias, Skills).
- Bitácora de prompts: `docs/specs/prompt-logbook-2.md` (PL-15..PL-18).
- Informe de revisión humana: `docs/e3/informe-revision-humana.md`.
- Pipeline: `evals/run_pipeline.py`, `evals/graders/`, `evals/reports/`.
- Constitución del proyecto: `.specify/memory/constitution.md`.
