# Research: Skills de verificación/evals/seguridad y revisión humana (Entregable 3, punto 4)

**Branch**: `010-skills-revision-humana` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## 1. Inventario de infraestructura reutilizable (auditoría previa)

El punto 4 exige Skills "distintas a las de las Entregas 1 y 2" pero el curso
no exige partirlas de cero: el Entregable 3 ya construyó los verificadores
que las Skills deben orquestar. Auditoría real del repositorio:

| Infraestructura | Ubicación | Qué aporta a la Skill |
| :--- | :--- | :--- |
| Detector de pruebas engañosas | `evals/graders/heuristica_pruebas.py` | `analizar(Path) -> dict` con 6 patrones (aserción vacía, trivial, sin aserciones, mock sustituye unidad, afirma sobre mock, aserción tragada); ya trata `pytest.raises` como aserción legítima (falso positivo corregido en PL-15). |
| Rúbrica 1-5 | `evals/graders/rubrica.yaml` | Escala, política de decisión y definición de las 4 dimensiones; `pruebas_enganosas` (peso 2) y `cobertura_casos_borde` son las que la Skill determinista puede puntuar. |
| Trazabilidad de pruebas | `skills/bdd-pytest-sync/scripts/bdd_pytest_sync.py` | Parsing AST de marcadores `rf()/nfr()/seg()` en decoradores, docstrings y `pytestmark` de módulo/clase (`cargar_pruebas`, `_funciones_de_prueba`); política E2-04/EV-02/SEG-05. |
| Batería de seguridad | `tests/security/` (20 pruebas, marcador `seg`) | Verificación V-batería de `seg-code-audit`; corre dentro de pytest con un solo comando. |
| Auditoría de dependencias | `scripts/auditar_dependencias.py` | `auditar(offline=bool) -> dict`: anti-alucinación + CVEs vía pip-audit o snapshot (`evals/seguridad/snapshot-dependencias.json`, fecha de corte); "no medido" declarado. |
| Secret-scanning (regresión) | `tests/security/test_seg_v3_secretos.py` | Regex y exclusiones legítimas ya probadas; la Skill comparte las reglas y la prueba queda como regresión. |
| Grader determinista | `evals/graders/grader_determinista.py` | `verificar_repo()` con 8 verificaciones; patrón `_ejecutar(nombre, comando)` para añadir las 2 nuevas (SK-11). |

## 2. Skills existentes (para garantizar "distintas")

| Skill | Entrega | Qué vigila |
| :--- | :--- | :--- |
| `rtm-audit` | E1 | Reglas A1–A9 de la especificación SDD/BDD y la RTM. |
| `ddd-bdd-impact` | E1 | Impacto de cambios de dominio DDD → BDD. |
| `arch-guard` | E2 | Fronteras de arquitectura B1–B6. |
| `bdd-pytest-sync` | E2 | Cobertura escenario Gherkin → prueba pytest (E2-04). |

`test-quality-guard` (calidad de las PRUEBAS con rúbrica) y `seg-code-audit`
(auditoría de SEGURIDAD del código generado) no solapan con ninguna: miden
dimensiones nuevas (engaños/edge-cases de pruebas y seguridad orquestada).

## 3. Materiales reales para el informe de revisión humana

Fuentes verificadas en el repositorio (nada se inventa):

1. **mypy nunca corrido** (PL-15): 19 errores de tipado al primer intento; 45
   tras re-resolver dependencias (patrón `responses` de fastapi); corregido de
   raíz con anotaciones/helpers de narrowing; hoy 0 errores en 159 archivos.
2. **Falsos positivos del detector/juez** (PL-15 + código): `pytest.raises`
   marcado "sin aserciones" (corregido en `heuristica_pruebas.py::_asserts_de`,
   docstring lo documenta); helpers `_x` exigidos como sin docstrings; el
   juez evaluaba archivos hermanos ajenos al artefacto (T-cb-05); calibración
   0,80 → 1,00 (`evals/calibracion/calibracion.md`).
3. **Error de criterio**: `-k diez_mb` no matcheaba ninguna prueba (exit 5).
4. **Sobrescritura de evidencia congelada**: `evidence/e2/load-nfr01.json`
   sobrescrito por mediciones E3; restaurado desde git; salidas redirigidas a
   `evidence/e3/`.
5. **shellHook del flake** (`uv sync`) depuraba el venv en cada entrada
   (PL-15); corregido para instalar ambos requirements.
6. **Brechas de seguridad de la IA** (PL-16): H-1 membresía cross-tenant y
   H-2 rol por cabecera en `deps.py` (código IA de E2); CVE de pytest 8.4.2
   (PYSEC-2026-1845); 36 pruebas rotas por el endurecimiento y reparadas con
   `tests/identidad.py`.

## 4. Decisiones de diseño (cerradas con revisión humana)

- **D1**: `test-quality-guard` importa `analizar()` de `heuristica_pruebas.py`
  (sys.path al directorio de graders) en lugar de copiarlo; misma semántica.
- **D2**: la dimensión `trazabilidad_requisitos` reutiliza el parsing AST de
  `bdd_pytest_sync.py` importándolo como módulo (es un script con funciones
  puras); el veredicto es Fail si alguna prueba queda huérfana.
- **D3**: la dimensión `casos_borde` usa heurística determinista documentada:
  proporción de pruebas con camino negativo (`pytest.raises`) y con límites
  exactos (parametrizaciones); umbral declarado en el contrato; lo no medible
  se declara.
- **D4**: `seg-code-audit` orquesta con `subprocess` los verificadores
  existentes (pytest -m seg, auditar_dependencias) y su propio barrido de
  secretos; offline por defecto (snapshot), `--online` opcional.
- **D5**: el barrido de secretos excluye placeholders documentados
  (`.env.example`), fixtures de ataque declarados (`tests/fixtures`,
  `evals/golden`) y el propio script de la Skill (sus regex); las exclusiones
  se listan en el contrato y en `REVISION.md`.
- **D6**: el grader añade 2 verificaciones nuevas invocando los scripts de
  las Skills; `audit_dependencias` (spec 009) se conserva; no se elimina ni
  duplica ninguna verificación existente.

## 5. Riesgos

- **R1**: heurística de casos borde demasiado laxa o ruidosa → se calibra con
  el árbol real y las mutaciones; lo ambiguo se declara "no medido".
- **R2**: duplicación con `test_seg_v3` en secret-scanning → la Skill es el
  orquestador ejecutable standalone; la prueba pytest queda como regresión;
  relación documentada en `REVISION.md`.
- **R3**: `bdd_pytest_sync.py` importado como módulo puede romperse si cambia
  → las Skills lo tratan como interfaz estable del proyecto (misma rama).
