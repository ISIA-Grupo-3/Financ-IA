# Contrato: Skill `seg-code-audit` (SK-05..SK-08)

**Spec**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) §1.2

## Propósito

Auditar deterministamente la **seguridad del código generado por IA** en un
solo comando: batería negativa, dependencias y secretos. Es la Skill de
"auditoría de seguridad en código generado" del punto 4 del curso.

## Entrada

- El repositorio versionado (raíz); sin argumentos de ruta.
- `--online`: usa pip-audit para CVEs (con red); por defecto `--offline`
  (snapshot versionado, determinista, sin red).

## Verificaciones y reglas

| Verificación | Regla (Fail si...) | Fuente reutilizada |
| :--- | :--- | :--- |
| `bateria_seguridad` | `pytest tests/security -m seg -q` no termina en verde (timeout 300 s). | Batería del spec 009 (20 pruebas negativas, marcador `seg`). |
| `dependencias` | `scripts/auditar_dependencias.py --offline` reporta hallazgos (paquete no instalado, versión fuera de rango, CVE del snapshot) o `no_medido`. | Auditoría del spec 009 (SEG-10); con `--online` usa pip-audit. |
| `secretos` | el barrido del árbol versionado (git ls-files) encuentra un patrón de secreto real, un `.env` versionado, o un `.env.example` con secretos en lugar de placeholders. | Regex propias documentadas; `tests/security/test_seg_v3_secretos.py` queda como prueba de regresión de las mismas reglas. |

### Patrones del barrido de secretos

- Tokens en asignaciones/cadenas: `AKIA[0-9A-Z]{16}`, `AIza[0-9A-Za-z_-]{35}`,
  `sk-[A-Za-z0-9]{20,}`, `ghp_[A-Za-z0-9]{36}`, `xox[baprs]-...`,
  `-----BEGIN ... PRIVATE KEY-----` (mismos patrones que la prueba de
  regresión `test_seg_v3_secretos.py`).
- `.env` versionado (debe estar solo en `.gitignore`); `.env.example` con
  valores que no sean placeholders (misma política que la prueba de
  regresión: claves TOKEN/KEY/PASSWORD/SECRET/DATABASE_URL vacías o
  `change-me*`).
- El "logs sin eco de secretos" NO es un chequeo estático: lo verifica la
  V-batería (`test_v3_logs_sin_token_ni_contenido_personal`), que ejecuta
  peticiones reales con un señuelo y comprueba el log.

### Exclusiones legítimas (documentadas, no conveniencia)

- Sufijos binarios (`.pdf`, `.png`, `.jpg`, ...) y rutas que no son archivos.
- Los patrones son formatos de credencial inequívocos (no placeholders ni
  asignaciones genéricas), por lo que el barrido no necesita exclusiones de
  ruta: los fixtures de ataque declarados y los placeholders no matchean.
  La prueba `tests/security/test_seg_v3_secretos.py` (regresión de las
  mismas reglas, sin exclusiones de ruta) y la Skill comparten este criterio.
- `.env.example`: placeholders documentados (`change-me-local`,
  `change-me-service-token`, vacíos) verificados por la política de claves
  sensibles.

Toda exclusión se lista aquí y en `REVISION.md`; un hallazgo real no se puede
excluir por conveniencia.

## Uso

```bash
# Auditoría completa (offline por defecto, determinista, sin red):
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py

# Con pip-audit para CVEs (requiere red):
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py --online

# Salida JSON para CI:
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py --json
```

## Salida

- Legible: por verificación, `PASS`/`FAIL` + hallazgos `archivo:línea` (el
  fragmento de un secreto se recorta, sin eco completo) + modo
  (`snapshot`/`pip-audit`) y fecha de corte en dependencias; resumen final.
- `--json`: `{ "modo", "verificaciones": [{nombre, veredicto, modo,
  hallazgos}], "resultado", "fecha" }`.
- Evidencia de la corrida oficial: `evidence/e3/seg-code-audit.md` (fecha,
  comando, salida — regla E2-05).

## Códigos de salida

| Código | Condición |
| :--- | :--- |
| `0` | Las tres verificaciones en Pass. |
| `1` | Alguna verificación en Fail (incluye "no medido" en dependencias). |
| `2` | No se puede ejecutar (sin git, sin tests/security, sin snapshot y sin red). Nunca Pass por omisión. |

## Mutaciones de regresión (REVISION.md)

- **M1**: inyectar en una copia un archivo versionado con un token de
  formato real (clave de acceso AWS: `AKIA` + 16 caracteres `[0-9A-Z]`; el
  literal no se versiona) en `src/` → verificación
  `secretos` Fail, exit 1.
- **M2 (control)**: la batería debe estar en verde contra el repo real
  (20/20) y las dependencias sin hallazgos en modo snapshot.

## Límites conocidos

- El barrido de secretos es estático y por regex: un secreto ofuscado o en
  formato no cubierto no se detecta (se declara como límite, no como Pass).
- La inyección de prompt real con Gemini no se mide sin `GEMINI_API_KEY`
  (hereda la declaración "no medido" del spec 009).
- No sustituye a `test_seg_v3_secretos.py`: la prueba pytest es la regresión
  en la suite; la Skill es el orquestador standalone y de grader.
