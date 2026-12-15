# Informe de Revisión Humana — Control sobre la IA (Entregable 3, punto 4)

- **Fecha:** 2026-12-15
- **Rama:** `entregable-3`
- **Autores:** Equipo FinancIA (revisión humana) sobre sesiones asistidas por
  IA (orquestador OpenCode: GLM 5.3 y DeepSeek V4.1 Flash; bitácoras PL-15,
  PL-16 y PL-17 de `docs/specs/prompt-logbook-2.md`)
- **Alcance:** Entregable 3 — specs 008 (pruebas/evals), 009 (seguridad) y
  010 (Skills y revisión humana)
- **Cumple:** SK-09, SK-10 del `specs/010-skills-revision-humana/spec.md`;
  insumo directo de la sección 5 («Construcción asistida por IA y revisión
  humana») del informe técnico consolidado.

## 1. Introducción

En este proyecto el 100 % del código y las configuraciones se genera con IA
y se revisa por una persona antes de integrarse (regla E2-01 de la
constitución). El control humano tiene tres capas: (1) verificadores
deterministas externos al modelo (`rtm-audit`, `arch-guard`,
`bdd-pytest-sync`, y ahora `test-quality-guard` y `seg-code-audit`), (2) el
pipeline de graders del spec 008 (determinista + LLM-as-a-Judge calibrado), y
(3) la revisión humana que interpreta hallazgos, calibra y decide. Este
informe documenta con ejemplos reales qué defectos ocultos, pruebas falsas
(false positives) y brechas de seguridad generó la IA durante esta etapa y
cómo intervino el equipo. **Nada se inventa**: cada fila cita su fuente
verificable en el repositorio.

## 2. Tabla de defectos, falsos positivos y brechas

| # | Defecto (qué generó la IA) | Dónde se detectó | Quién/cómo se corrigió | Evidencia |
| :--- | :--- | :--- | :--- | :--- |
| 1 | **Defectos ocultos de tipado**: `mypy` nunca se había corrido sobre el código del E2; al primer intento aparecieron **19 errores** y, tras re-resolver dependencias (fastapi más nuevo), **45** — el patrón `responses` de los routers y fechas `date` en el adaptador simulado no tipaban. | Primera corrida de `mypy` al instrumentar el grader determinista (EV-07), spec 008. | El equipo corrigió de raíz: anotación de `RESPUESTAS_ERROR`, helpers de narrowing (`exigir_usuario`, `_confirmacion_de`, `_anulacion_de`), plugin `pydantic.mypy`, `CursorResult` para `rowcount`. Hoy: 0 errores en 159 archivos. | PL-15; gates de `README.md` §14.5 |
| 2 | **Falso positivo del detector de pruebas engañosas**: marcaba `pytest.raises` como «sin aserciones» (siendo una aserción legítima: el test falla si no se lanza) y exigía docstrings a helpers privados `_x`. | Revisión humana de la primera versión del detector (spec 008) antes de aceptarlo. | Se corrigió `_asserts_de` para contar `with pytest.raises/warns` como aserciones; los helpers dejaron de auditarse (solo se evalúan funciones `test_*`). El docstring del código documenta la corrección. | `evals/graders/heuristica_pruebas.py` (docstring de `_asserts_de`); PL-15 |
| 3 | **Falso positivo del LLM-as-a-Judge**: el juez evaluaba archivos hermanos ajenos al artefacto bajo juicio (tarea T-cb-05), atribuyendo al candidato contenido que no le pertenecía. | Calibración humano vs. juez (EV-09): acuerdo inicial 0,80, justo en el umbral. | El equipo acotó el contexto que se pasa al juez al artefacto de la tarea y re-calibró: acuerdo Pass/Fail **1,00** (desacuerdo máximo aceptado 0,20). | `evals/calibracion/calibracion.md`; PL-15 |
| 4 | **Error de criterio en la selección de pruebas**: `-k diez_mb` no matcheaba ninguna prueba (pytest exit 5: «no tests ran»), lo que habría invalidado una medición NFR al creer que «pasó». | Corrida de la medición NFR del spec 008 (EV-04). | El equipo verificó el selector contra los nombres reales de las pruebas y usó el patrón correcto; la política de «exit distinto de 0 nunca es Pass» quedó en el grader (EV-07). | PL-15; `evals/graders/grader_determinista.py` (política de exit codes) |
| 5 | **Sobrescritura de evidencia congelada**: las mediciones E3 sobrescribieron `evidence/e2/load-nfr01.json`, evidencia oficial del Entregable 2. | Revisión humana del diff antes del commit del spec 008. | El equipo restauró el archivo desde git y redirigió todas las salidas E3 a `evidence/e3/` (política que quedó en `evidence/e3/README.md`). | `evidence/e2/load-nfr01.json` (restaurado); `evidence/e3/README.md` |
| 6 | **Defecto de entorno reproducible**: el `shellHook` del flake ejecutaba `uv sync`, que depuraba el venv a un entorno mínimo (desinstalaba pytest en cada entrada de shell), rompiendo la reproducibilidad. | Al reproducir las corridas del spec 008 en una nueva shell NixOS. | El equipo cambió el shellHook para instalar `requirements.txt` + `requirements-dev.txt` (reproducible); `ruff` pasa al PATH del flake con fallback en el grader. | PL-15; `flake.nix`; `evals/graders/grader_determinista.py::_resolver_comando` |
| 7 | **Brecha de seguridad H-1 (control de acceso roto)**: `deps.py::obtener_actor` aceptaba `X-Organizacion-Id`/`X-User-Id` sin validar membresía contra `identidad.usuarios`: cualquier usuario registrado podía leer y confirmar gastos de otra organización (cross-tenant). | Modelado de amenazas + batería negativa del spec 009: 6 ataques V1 triunfaron contra el código sin endurecer (corrida «antes»). | El equipo endureció `obtener_actor` (membresía + estado activo + 401 genérico que no revela la condición fallida); la batería pasó de 6 ataques triunfantes a 20/20 bloqueados. | PL-16; `evidence/e3/seguridad-antes.md`, `evidence/e3/seguridad-despues.md`; `src/financia/api/deps.py` |
| 8 | **Brecha de seguridad H-2 (escalamiento de rol por cabecera)**: el rol efectivo se tomaba de `X-Rol` sin contrastar el registro: un tesorero podía declararse `admin` y falsificar la autoría de la bitácora (`RF-13`). | Misma batería V1 del spec 009 (ataque de escalamiento). | El rol efectivo pasa a resolverse desde `Usuario.rol` en el registro; una cabecera que no coincide con el rol registrado recibe 401. | PL-16; `evidence/e3/seguridad-antes.md`; `src/financia/api/deps.py` |
| 9 | **Dependencia vulnerable**: `pip-audit` encontró **pytest 8.4.2** vulnerable (PYSEC-2026-1845 / CVE-2025-71176 / GHSA-6w46-j5rx-g56g) en el entorno de desarrollo. | Auditoría de dependencias del spec 009 (SEG-10). | El equipo actualizó pytest a 9.2.0 y pytest-asyncio a 1.5.0, re-ejecutó la suite completa (189 en verde) y archivó la corrida oficial sin hallazgos. | PL-16; `evidence/e3/dependencias-audit.md` |
| 10 | **Regresión inducida por el endurecimiento**: el fix de H-1/H-2 rompió **36 pruebas de integración** que usaban identidades no sembradas (usuarios/organizaciones aleatorios que la membresía ahora rechaza). | Corrida de la suite completa tras aplicar el endurecimiento (spec 009). | El equipo creó `tests/identidad.py` (`sembrar_identidad`) para que los helpers siembren organización+usuario reales; la suite volvió a 189 en verde sin debilitar el control. | PL-16; `tests/identidad.py` |
| 11 | **Defecto de ruta en la Skill `test-quality-guard`** (spec 010): la primera versión resolvía la raíz del repo con `parents[2]` (apuntaba a `skills/`) y no encontraba los módulos que reutiliza. | Primera ejecución real de la Skill: `ModuleNotFoundError` inmediato. | Corregido a `parents[3]`; la corrida oficial quedó en verde. | `skills/test-quality-guard/REVISION.md` §2 (defecto 1) |
| 12 | **Falso positivo por diseño evitado en `test-quality-guard`**: auditar artefactos del Golden Dataset con la política E2-04 los habría marcado todos como «huérfanos» (no declaran requisito por diseño). | Revisión humana del alcance antes de la corrida contra T-CTRL-02. | La dimensión `trazabilidad_requisitos` declara `no_aplica` fuera de `tests/`; lo mismo con `casos_borde` en muestras < 10 funciones. | `skills/test-quality-guard/REVISION.md` §1-2 |
| 13 | **La IA versionó un token con formato de credencial real**: al documentar la mutación M1 de `seg-code-audit`, el orquestador escribió el literal de ejemplo (clave de acceso AWS) en `REVISION.md` y en el contrato del spec 010. La regresión `test_v3_sin_secretos_en_el_arbol_versionado` lo detectó en cuanto los archivos pasaron a estar rastreados por git (el barrido escanea `git ls-files`), y el grader `--repo` quedó en FAIL. | Gate de commit del punto 5: `pytest` con cobertura y `seg-code-audit` en rojo; causa raíz: el detector solo ve archivos rastreados, por lo que el commit 1 lo dejó pasar sin darse cuenta. | El equipo reescribió la documentación sin el literal (descripción del formato, no del token) y re-ejecutó los gates en verde. El propio control de secretos atrapó al orquestador que lo construyó. | `tests/security/test_seg_v3_secretos.py`; commit de corrección del punto 5; PL-18 |

## 3. Lectura del patrón

Los 13 casos muestran tres lecciones que se repiten:

1. **La IA genera código que aparenta correcto.** Los defectos más graves
   (H-1/H-2) vivían en código funcional, revisado y con 116 pruebas en
   verde: nadie «ve» una membresía no validada hasta que un ataque la
   expone. La verificación determinista y adversarial (batería negativa)
   encontró lo que la revisión de flujo feliz no encontró.
2. **Los verificadores también se equivocan — y su corrección es humana.**
   El detector marcaba `pytest.raises` como engaño y el juez leía archivos
   ajenos: falsos positivos que solo la calibración humana (acuerdo 0,80 →
   1,00) detectó y corrigió. Un verificador sin revisión humana habría
   bloqueado trabajo legítimo o desacreditado al pipeline.
3. **La reproducibilidad es una cadena, no un comando.** mypy sin correr,
   un shellHook que depura el venv, un selector `-k` que no matchea, una
   evidencia congelada sobrescrita: ninguno es un defecto del producto, y
   todos habrían invalidado las mediciones del Entregable. La regla E2-05
   (fecha, comando, salida) y la política de «nunca Pass por omisión»
   existen por esto.

## 4. Qué se hizo institucionalmente

La respuesta del equipo no fue corregir y seguir: cada clase de defecto
quedó capturada en un control permanente (principio V de la constitución):

| Clase de defecto | Control permanente |
| :--- | :--- |
| Pruebas engañosas y sin trazabilidad | Skill `test-quality-guard` (spec 010) en el grader `--repo`. |
| Regresiones de seguridad, CVEs, secretos | Skill `seg-code-audit` (spec 010) en el grader `--repo`; batería `tests/security` y `auditar_dependencias.py` (spec 009). |
| Tipado roto / deuda oculta | `mypy` como verificación del grader (spec 008), 0 errores en 159 archivos. |
| Juez descalibrado | Rúbrica versionada + calibración humano vs. juez (EV-09), a repetir con cada cambio de rúbrica. |
| Evidencia no reproducible | Regla E2-05 + `evidence/e3/README.md` con comando y salida por corrida. |

## 5. Fuentes

- Bitácoras PL-15, PL-16 y PL-17: `docs/specs/prompt-logbook-2.md`.
- Evidencia: `evidence/e3/` (corridas oficiales) y `evidence/e2/` (E2).
- Specs: `specs/008-pruebas-evals-graders/`, `specs/009-seguridad-codigo-ia/`,
  `specs/010-skills-revision-humana/`.
- Revisión humana de las Skills nuevas:
  `skills/test-quality-guard/REVISION.md`, `skills/seg-code-audit/REVISION.md`.
