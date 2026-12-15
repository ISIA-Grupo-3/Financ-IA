# REVISION — seg-code-audit (SK-08)

- **Fecha:** 2026-12-15
- **Rama:** `entregable-3`
- **Modelo que generó la Skill:** GLM 5.3 (orquestador OpenCode)
- **Revisor humano:** integrante del equipo FinancIA (revisión par de la
  sesión IA; registro PL-17)
- **Fuente de verdad aplicada:** spec 010 (SK-05..SK-08),
  `contracts/skill-seg-code-audit.md`, specs 008/009 (EV-12, SEG-04, SEG-10,
  SEG-12) y `tests/security/test_seg_v3_secretos.py` (dueño de los patrones
  de credencial).
- **Naturaleza:** verificador determinista, sin IA; offline por defecto (sin
  red). El código de la Skill es
  `skills/seg-code-audit/scripts/seg_code_audit.py`; las reglas están
  descritas en `skills/seg-code-audit/SKILL.md`.

## 1. Decisiones de alcance tomadas con revisión humana

1. **Orquestar, no reimplementar**: V-batería invoca `pytest tests/security
   -m seg` (spec 009) y V-dependencias invoca
   `scripts/auditar_dependencias.py` (spec 009). La Skill no contiene una
   segunda implementación de ninguna verificación.
2. **Un solo dueño de los patrones de secretos**: el barrido usa los mismos
   seis patrones de credencial de `test_seg_v3_secretos.py` (regresión de la
   suite). La relación se documenta aquí y en el SKILL.md: si un patrón
   cambia, cambia en ambos y la prueba de regresión lo exige en cada corrida
   de la suite.
3. **Offline por defecto**: la corrida oficial y el grader usan el snapshot
   versionado (determinista, sin red, con fecha de corte); `--online` queda
   como opción con red. "No medido" es Fail, nunca Pass (SEG-10).
4. **Sin exclusiones de ruta en el barrido**: los patrones son formatos de
   credencial inequívocos (AKIA…, AIza…, sk-…, ghp_…, xox…, PRIVATE KEY), así
   que los placeholders (`change-me*`) y los fixtures de ataque declarados no
   matchean. El contrato original preveía exclusiones por conveniencia; se
   eliminaron: un hallazgo real no se puede excluir por ruta.
5. **"Logs sin eco" no es estático**: el chequeo de que los logs no filtran
   credenciales requiere ejecutar peticiones reales con un señuelo; lo hace
   la V-batería (`test_v3_logs_sin_token_ni_contenido_personal`). La Skill no
   finge un chequeo estático de logs.

## 2. Informe de revisión humana de la primera versión

| # | Defecto de la primera versión | Tipo | Cómo se detectó | Corrección |
| :--- | :--- | :--- | :--- | :--- |
| 1 | El contrato incluía "Logs: asignaciones de token a variables de log en `src/`" como chequeo estático del barrido: un análisis estático de eso produce falsos positivos (interpolaciones legítimas) y no verifica el comportamiento real. | Regla no verificable estáticamente | Revisión del alcance contra `test_seg_v3_secretos.py`: el chequeo real de logs ejecuta peticiones con un señuelo y examina `capsys`. | Se movió a la cobertura de V-batería; contrato y SKILL.md lo declaran explícitamente. |
| 2 | El contrato preveía exclusiones de ruta (`tests/fixtures`, `evals/golden`, el propio script): innecesarias con patrones inequívocos y peligrosas (excluir por conveniencia). | Regla demasiado laxa | Contraste con la prueba de regresión, que escanea TODO el árbol versionado sin exclusiones y está en verde. | Sin exclusiones de ruta; solo sufijos binarios y no-archivos. |
| 3 | `import re` local dentro de `_iterar_patron` (import tardío innecesario). | Olor de código | Auto-revisión del diff antes de la corrida oficial. | Import al inicio del módulo. |
| 4 | El resumen legible imprimía la salida completa de una verificación fallida: ruido. | Ruido de salida | Corrida de humo con la batería en verde; se probó el camino fail con la mutación M1. | Cola de 8 líneas (`salida[-8:]`) solo cuando la verificación no pasó. |

**Conclusión de la revisión:** la primera versión era funcional pero dos
reglas del contrato no eran honestas (chequeo estático de logs, exclusiones
por conveniencia); se corrigieron antes de la corrida oficial.

## 3. Verificación sobre el repo real

Comando:

```bash
.venv/bin/python skills/seg-code-audit/scripts/seg_code_audit.py
```

Salida real (2026-12-15, modo offline):

```text
seg-code-audit — modo offline
  [PASS] bateria_seguridad (pytest)
  [PASS] dependencias (snapshot)
  [PASS] secretos (git+regex)
      archivos rastreados: 535
OK: auditoría de seguridad del código IA en verde.
```

Exit 0. La batería corre 20 pruebas negativas (requiere el stack de la
sección 2 del README); las dependencias verifican 26 paquetes contra el
snapshot con fecha de corte 2026-12-15; el barrido recorre los 535 archivos
versionados.

## 4. Prueba de mutación

La mutación se aplicó sobre una copia del repositorio (solo archivos
versionados vía `git archive HEAD` + `.env` local + `git init`) en
`/tmp/.../opencode/sca-mutacion/`.

### M1 — secreto versionado inyectado: `secretos` debe fallar

Mutación: `src/financia/token_mutacion.py` con
`API_KEY = "AKIA" + 16 caracteres [0-9A-Z]` (clave de acceso con formato
AWS real; el literal exacto no se versiona para no disparar el propio
barrido).

Salida real (exit 1):

```text
seg-code-audit — modo offline
  [FAIL] bateria_seguridad (pytest)
  [PASS] dependencias (snapshot)
  [FAIL] secretos (git+regex)
      aws_access_key src/financia/token_mutacion.py:1 — credencial con formato real versionada (patrón aws_access_key); fragmento recortado
      archivos rastreados: 534
RESULTADO: FAIL
```

**Doble detección**: la V-bateria también falló en la copia, precisamente por
la prueba de regresión
`test_v3_sin_secretos_en_el_arbol_versionado` (1 failed, 19 passed): la
mutación es detectada tanto por el barrido de la Skill como por la regresión
de la suite. Las dos capas comparten reglas y convergen — es la evidencia de
que la relación Skill ↔ regresión no diverge.

## 5. Riesgos abiertos

- El barrido es estático y por regex: un secreto ofuscado, troceado o en un
  formato no cubierto no se detecta (límite declarado, no Pass).
- La inyección de prompt real con Gemini no se mide sin `GEMINI_API_KEY`
  (hereda "no medido" del spec 009).
- La V-batería requiere PostgreSQL levantado; sin el stack, la verificación
  es `error` (nunca Pass por omisión).
- El snapshot de dependencias tiene fecha de corte: CVEs publicados después
  de la corte solo se detectan con `--online` o regenerando el snapshot.
