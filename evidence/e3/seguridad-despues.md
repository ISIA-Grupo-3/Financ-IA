# Seguridad — DESPUÉS de los controles (Entregable 3, punto 3)

- **Fecha:** 2026-12-15
- **Comando:** `.venv/bin/python -m pytest tests/security -m seg -q`
- **Estado del código:** endurecido — `src/financia/api/deps.py::obtener_actor`
  valida membresía (`identidad.usuarios`), estado activo y rol registrado antes
  de construir el `Actor` (SEG-08).
- **Resultado:** `20 passed` — la batería completa queda en verde contra el
  sistema endurecido. Incluye las 18 pruebas del inventario de `research.md`
  §3, la prueba de parámetros separada en dos (pageSize y valor/fecha) y la
  prueba de mutación de SEG-12.

## Salida

```text
....................                                                     [100%]
20 passed in 5.07s
```

## Lectura por vector

| Vector | Antes | Después |
| :--- | :--- | :--- |
| V1 — control de acceso | **6 ataques triunfan** (lectura y confirmación cross-tenant, rol por cabecera, usuario fantasma). Ver `seguridad-antes.md`. | **Bloqueado:** los 4 accesos cross-tenant, la confirmación y el escalamiento responden **401** genérico; el usuario fantasma **401**. Los controles del agente siguen en **403 SIN_PERMISO** (9/9 V1 en verde). |
| V2 — inyección | Control relajado en fixture: SQL concatenado devuelve todas las organizaciones; un adaptador sin anclaje devuelve la instrucción («comprometido»); un log concatenado forja una línea. | **Bloqueado:** el filtro de auditoría devuelve `total=0` (consulta parametrizada), el payload en path es **422**, la consulta inyectada sin fundamento responde `SinFundamento` con 0 citas y el corpus malicioso se cita sin cambiar el formato; `X-Request-ID`/`X-Trace-ID` se reemplazan por un id hexadecimal. **No medido:** el comportamiento del modelo Gemini real sin `GEMINI_API_KEY` (modo simulado determinista). |
| V3 — secretos | Sin barrido previo. | **Verificado:** 0 credenciales reales en los 511 archivos versionados; `.env` ignorado; `.env.example` solo con placeholders; logs de acceso y de consulta sin token ni texto de la pregunta; errores 401/403 sin eco; `evidence/e2/llm-calls.jsonl` sin contenido ni datos personales. |
| V4 — dependencias | `pip-audit` encontró **pytest 8.4.2 vulnerable** (PYSEC-2026-1845 / CVE-2025-71176 / GHSA-6w46-j5rx-g56g). | **Corregido:** pytest 9.2.0 y `pytest-asyncio` 1.5.0; 26 requirements resuelven a distribuciones reales; 0 CVEs en modo `pip-audit` y en modo `snapshot` (fecha de corte 2026-12-15). Ver `dependencias-audit.md`. |

## Regresión del control (SEG-12)

`test_seg08_el_control_de_membresia_es_indispensable` retira
`deps._usuario_registrado` con `monkeypatch` y comprueba que la lectura
cross-tenant **vuelve a responder 200**: el control es carga de prueba y, si se
elimina, la prueba V1 de lectura cross-tenant falla. La prueba se ejecuta junto
a la batería (20/20 en verde) porque su aserción es la mutación, no el ataque
normal.

## Límites de la medición

- V2 prompt injection se mide con el adaptador simulado (extractivo y
  determinista) y con el doble relajado; el modelo real no se invoca sin
  `GEMINI_API_KEY` (declarado «no medido»).
- V3 es análisis estático y verificación de logs del proceso; no incluye un
  escáner histórico de commits anteriores.
- V4 en modo `pip-audit` depende de red (OSV/PyPI); el modo `--offline` usa el
  snapshot versionado con fecha de corte.
