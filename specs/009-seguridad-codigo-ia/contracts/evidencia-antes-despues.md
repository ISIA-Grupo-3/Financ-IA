# Contrato: Evidencia antes/después del punto 3 (SEG-06)

**Branch**: `009-seguridad-codigo-ia` | **Date**: 2026-12-15

## Archivos

| Archivo | Contenido |
| :--- | :--- |
| `evidence/e3/seguridad-antes.md` | Salida de la corrida de la batería contra el código SIN endurecer: los ataques V1 (membresía, rol) triunfan (pruebas en rojo), con fecha, comando y salida. |
| `evidence/e3/seguridad-despues.md` | Salida de la corrida completa tras el endurecimiento: 20/20 en verde, con fecha, comando y salida. |
| `evidence/e3/dependencias-audit.md` | Salida de `scripts/auditar_dependencias.py` (modo, fecha de corte, hallazgos). |

## Reglas (hereda E2-05)

1. Cada archivo MUST declarar: fecha ISO, comando exacto reproducible y
   salida relevante (resumida si es extensa).
2. La corrida "antes" de las vulnerabilidades reales (V1) es la salida de
   `pytest tests/security` ejecutada contra `deps.py` sin el control de
   membresía/rol, en el orden natural de implementación (las pruebas se
   escriben primero). El archivo MUST citar el estado del código en esa
   corrida (sin endurecer).
3. Los vectores mitigados por diseño (V2 SQL, V3 logs) no afirman que el
   sistema era vulnerable: su "antes" vive dentro de la propia prueba como
   doble vulnerable en fixture y la evidencia lo declara con la frase
   «control relajado».
4. Lo no medido se declara «no medido» con su razón; nunca se inventa.
5. La evidencia es reproducible: un tercero puede re-ejecutar el comando
   "después" y obtener el mismo veredicto.

## Formato

```markdown
# Seguridad — <antes|después> (Entregable 3, punto 3)

- **Fecha:** 2026-12-15
- **Comando:** `.venv/bin/python -m pytest tests/security -m seg -q`
- **Estado del código:** <sin endurecer | endurecido (SEG-08)>

## Salida

    <salida de pytest: resumen de pruebas y resultado>

## Lectura por vector

| Vector | Antes | Después |
| :--- | :--- | :--- |
| V1 | <ataque triunfa: qué pasó> | <bloqueado: código HTTP> |
| V2 | control relajado en fixture: <qué pasó> | <bloqueado> |
| V3 | <verificación> | <verificación> |
| V4 | <modo y hallazgos> | <modo y hallazgos> |
```
