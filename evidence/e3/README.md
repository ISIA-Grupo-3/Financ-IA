# Evidencia — Entregable 3

Evidencia reproducible de las corridas del Entregable 3 (hereda la regla
E2-05 de la constitución: toda medición deja fecha, comando ejecutado y
salida; un NFR sin medición reproducible no se declara cumplido).

## Convención

Cada corrida de la suite, del pipeline de evals o de una medición NFR deja
aquí un archivo con:

1. **Fecha** de la corrida.
2. **Comando exacto** ejecutado (reproducible literalmente).
3. **Salida** relevante (resumida si es extensa).

## Contenido esperado (Spec 008)

| Archivo | Qué evidencia | Tarea |
| :--- | :--- | :--- |
| `cobertura-baseline.md` | Cobertura por paquete antes de ampliar la suite. | T004 |
| `bdd-sync-baseline.md` | Emparejamiento escenario↔prueba inicial. | T005 |
| `cobertura-final.md` | Cobertura ≥ 80 % por paquete tras US1. | T016 |
| `dataset-valido.md` | Salida del validador del Golden Dataset. | T023 |
| `corrida-control.md` | Juego de control del pipeline (T-CTRL-01/02). | T030 |
| `corrida-dataset.md` | Corrida completa del dataset (modo simulado). | T032 |
| `calibracion.md` | Matriz de acuerdo humano vs. juez. | T031 |

Los NFR medidos (NFR-01..04, NFR-08, NFR-09) se archivan aquí vía
`scripts/medir_nfr_e3.py` (EV-04).

## Contenido de la capa de seguridad (spec 009, punto 3)

| Archivo | Qué evidencia | Tarea |
| :--- | :--- | :--- |
| `seguridad-antes.md` | Batería V1 contra `deps.py` sin membresía/rol: 6 ataques triunfan (rojo). | T006 |
| `seguridad-despues.md` | 20/20 pruebas de seguridad en verde, lectura por vector y límites de medición («no medido»). | T015, T021 |
| `dependencias-audit.md` | `auditar_dependencias.py` en modo `pip-audit` y `snapshot`; CVE de pytest corregido. | T019 |

Los comandos oficiales son:

```bash
.venv/bin/python -m pytest tests/security -m seg -q
.venv/bin/python scripts/auditar_dependencias.py
.venv/bin/python scripts/auditar_dependencias.py --offline
```

## Contenido de la capa de control sobre la IA (spec 010, punto 4)

| Archivo | Qué evidencia |
| :--- | :--- |
| `test-quality-guard.md` | Corrida oficial de la Skill de calidad de pruebas IA (3 dimensiones Pass) + control positivo T-CTRL-02. |
| `seg-code-audit.md` | Corrida oficial offline de la Skill de auditoría de seguridad (batería, dependencias snapshot, secretos). |

Los comandos oficiales son:

```bash
.venv/bin/python skills/test-quality-guard/scripts/test_quality_guard.py
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py
```

La revisión humana de cada Skill (defectos de la primera versión y mutaciones
de regresión) vive en `skills/{test-quality-guard,seg-code-audit}/REVISION.md`,
y el informe consolidado de revisión humana del Entregable 3 en
`docs/e3/informe-revision-humana.md`.

