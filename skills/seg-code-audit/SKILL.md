---
name: seg-code-audit
description: >
  Skill determinista de auditoría de seguridad del código generado por IA
  (Entregable 3, punto 4). Orquesta en un solo comando tres verificaciones:
  la batería negativa tests/security (spec 009), la auditoría de dependencias
  anti-alucinación + CVEs (scripts/auditar_dependencias.py, offline por
  defecto con snapshot) y un barrido de secretos del árbol versionado con los
  mismos patrones que la prueba de regresión test_seg_v3. Sin IA; sin red en
  modo offline. Ejecutar:
  .venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py
---

# seg-code-audit — Auditoría de seguridad del código IA

Verificador determinista y externo al modelo que generó el código. Es la
Skill de "auditoría de seguridad en código generado" del punto 4 del
Entregable 3: **reutiliza** la batería negativa y la auditoría de
dependencias del spec 009 y añade el barrido de secretos — no duplica ningún
verificador.

## Cuándo usarlo

- Antes de integrar código generado por IA que toque `src/`, `tests/security/`
  o los requirements.
- Al cerrar una sesión del pipeline de evals (el grader la invoca).
- Antes de un release o de la entrega, como resumen de seguridad.
- En CI, junto con `pytest`, `arch-guard` y `rtm-audit`.

## Entrada

- El repositorio versionado completo (raíz); sin argumentos de ruta.
- `--online`: CVEs vía pip-audit (con red); por defecto `--offline`
  (snapshot versionado, determinista, sin red).

## Reglas (verificaciones)

| Verificación | Verifica | Fail si... | Fuente reutilizada |
| :--- | :--- | :--- | :--- |
| **bateria_seguridad** | La batería negativa del spec 009 (20 pruebas: cross-tenant, escalamiento, inyección, secretos, dependencias, parámetros). | `pytest tests/security -m seg -q` no está en verde (timeout 300 s). | `tests/security/` (spec 009, SEG-04). |
| **dependencias** | Anti-alucinación (todo requirement resuelve a un paquete real) + CVEs conocidos. | hay hallazgos o "no medido" (sin snapshot y sin red nunca es Pass). | `scripts/auditar_dependencias.py` (SEG-10). |
| **secretos** | Credenciales con formato real versionadas (AKIA/AIza/sk-/ghp_/xox-/PRIVATE KEY), `.env` versionado o fuera de `.gitignore`, `.env.example` con valores no-placeholder en claves sensibles. | algún hallazgo `archivo:línea`. | Mismos patrones que `tests/security/test_seg_v3_secretos.py` (regresión de las mismas reglas). |

- El chequeo "logs sin eco de secretos" lo hace la V-batería
  (`test_v3_logs_sin_token_ni_contenido_personal`), que ejecuta peticiones
  reales con un señuelo: no es un chequeo estático y no se finge aquí.
- Los patrones son formatos de credencial inequívocos: los placeholders
  (`change-me*`) y los fixtures de ataque declarados no matchean, así que el
  barrido no necesita exclusiones de ruta (mismo criterio que la regresión).

## Uso

```bash
# Auditoría completa (offline por defecto, determinista, sin red):
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py

# CVEs con pip-audit (requiere red):
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py --online

# Salida JSON para CI:
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py --json
```

## Salida

- Legible: por verificación, `PASS`/`FAIL` + modo (`pytest`/`snapshot`/
  `pip-audit`/`git+regex`) + hallazgos `archivo:línea — detalle` (el
  fragmento del secreto se recorta, sin eco completo) + cola de la salida si
  falló; resumen final.
- `--json`: `{skill, modo, verificaciones: [{nombre, veredicto, modo,
  hallazgos, salida}], resultado, fecha}`.
- Evidencia de la corrida oficial: `evidence/e3/seg-code-audit.md` (fecha,
  comando y salida — regla E2-05).

## Códigos de salida

| Código | Condición |
| :--- | :--- |
| `0` | Las tres verificaciones en Pass. |
| `1` | Alguna verificación en Fail (incluye "no medido" en dependencias). |
| `2` | No se puede ejecutar (sin git, sin tests/security, error de subprocess). Nunca Pass por omisión. |

## Límites conocidos

- El barrido de secretos es estático y por regex: un secreto ofuscado o en
  formato no cubierto no se detecta (se declara como límite, no como Pass).
- La inyección de prompt real con Gemini no se mide sin `GEMINI_API_KEY`
  (hereda la declaración "no medido" del spec 009).
- No sustituye a `test_seg_v3_secretos.py`: la prueba pytest es la regresión
  dentro de la suite; esta Skill es el orquestador standalone y del grader.
- La V-batería requiere el stack de la sección 2 del README (PostgreSQL).

## Evidencia

- Corrida oficial offline: `evidence/e3/seg-code-audit.md`.
- Revisión humana, relación con `test_seg_v3` y mutación M1:
  `skills/seg-code-audit/REVISION.md`.
- Contrato: `specs/010-skills-revision-humana/contracts/skill-seg-code-audit.md`.
