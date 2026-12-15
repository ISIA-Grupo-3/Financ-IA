# Contrato: Informe de revisión humana (SK-09, SK-10)

**Spec**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) §1.3

## Propósito

Documentar con **ejemplos reales** qué defectos ocultos, pruebas falsas
(false positives) o brechas de seguridad generó la IA durante el Entregable 3
y cómo intervino el equipo para corregirlos. Es el segundo entregable literal
del punto 4 del curso y el insumo directo de la sección 5 del informe técnico
consolidado (punto 5.1).

## Ubicación

`docs/e3/informe-revision-humana.md` (versión: rama `entregable-3`).

## Estructura obligatoria

1. **Encabezado**: fecha, rama, autores (equipo + sesión IA), alcance
   (Entregable 3: specs 008, 009 y 010).
2. **Introducción**: qué es el control humano sobre la IA en este proyecto
   (constitución: generación 100 % asistida + verificación determinista
   externa + revisión humana con evidencia).
3. **Tabla de defectos**: una fila por defecto con las columnas EXACTAS:
   - **Defecto**: qué generó la IA (defecto oculto, falso positivo, brecha).
   - **Dónde se detectó**: verificador, corrida o revisión que lo expuso.
   - **Quién/cómo se corrigió**: intervención del equipo.
   - **Evidencia**: fuente real citable (PL-xx, archivo de `evidence/`,
     código con ruta, commit).
4. **Lectura del patrón**: qué muestran los defectos en conjunto (la IA
   genera código que aparenta correcto; los verificadores deterministas y la
   revisión humana lo exponen; los verificadores también generan falsos
   positivos y la calibración humana los corrige).
5. **Qué se hizo institucionalmente**: las dos Skills nuevas del spec 010
   como respuesta (control permanente, no de una sola vez).

## Inventario de materiales reales (obligatorio, cerrado)

| # | Defecto | Fuente |
| :--- | :--- | :--- |
| 1 | `mypy` nunca se había corrido: 19 errores de tipado al primer intento y 45 tras re-resolver dependencias (patrón `responses` de fastapi) — defectos ocultos del código IA de E2. | PL-15 |
| 2 | Falso positivo del detector: `pytest.raises` marcado como "sin aserciones"; helpers `_x` exigidos como falta de docstrings. | PL-15 + `evals/graders/heuristica_pruebas.py` (docstring de `_asserts_de`) |
| 3 | Falso positivo del juez: evaluaba archivos hermanos ajenos al artefacto (T-cb-05); calibración corrigió el acuerdo de 0,80 a 1,00. | PL-15 + `evals/calibracion/calibracion.md` |
| 4 | Error de criterio: `-k diez_mb` no matcheaba ninguna prueba (exit 5). | PL-15 |
| 5 | Las mediciones E3 sobrescribieron evidencia congelada de E2 (`evidence/e2/load-nfr01.json`); restaurada desde git; salidas redirigidas a `evidence/e3/`. | PL-15 + `evidence/e2/load-nfr01.json` (git) |
| 6 | El shellHook del flake (`uv sync`) depuraba el venv en cada entrada. | PL-15 + `flake.nix` |
| 7 | Brecha H-1: `deps.py::obtener_actor` aceptaba cabeceras sin validar membresía usuario↔organización (lectura/confirmación cross-tenant). | PL-16 + `evidence/e3/seguridad-antes.md` |
| 8 | Brecha H-2: el rol se tomaba de `X-Rol` sin contrastar el registro (falsificación de autoría en la bitácora). | PL-16 + `evidence/e3/seguridad-antes.md` |
| 9 | Dependencia vulnerable: pytest 8.4.2 (PYSEC-2026-1845 / CVE-2025-71176 / GHSA-6w46-j5rx-g56g). | PL-16 + `evidence/e3/dependencias-audit.md` |
| 10 | El endurecimiento rompió 36 pruebas de integración con identidades no sembradas; reparadas con `tests/identidad.py`. | PL-16 |

**Regla de integridad**: nada se inventa; si un material no tiene fuente
verificable, no entra. Nuevos defectos que surjan durante la implementación
del spec 010 se registran igual (con su fuente) y en PL-17.

## Criterios de aceptación

- Cada fila de la tabla remite a una fuente real existente en el repositorio.
- La tabla cubre los tres tipos exigidos por el curso: defectos ocultos,
  pruebas falsas/false positives y brechas de seguridad.
- La sección 5 del informe consolidado (punto 5.1) puede derivarse del
  informe sin re-investigar (SK-10).
