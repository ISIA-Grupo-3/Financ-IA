# Evidencia C13: consolidación del Entregable 2 en grupo-3-e2.docx

- **Fecha:** 2026-12-07
- **Rama:** `entregable-2` (commit previo `841753d`)
- **Modelo de la sesión:** Claude Haiku 5.5 (`opencode-go/claude-haiku-5-5`)
- **Alcance:** documentación (`docs/e2/`), figuras, plantilla de estilos, script de build y evidencia. No cambia código de la aplicación, ni `docs/specs/sdd/*.yaml`, ni `docs/specs/features/*.feature`, ni la matriz RTM.
- **Restricción:** no se genera ningún PDF. El build usa pypandoc-binary; no se invoca Word, LibreOffice ni COM.

## 1. Paso 0: auditoría previa

Historial (`git log --oneline -20`):

```text
841753d feat(medicion): cerrar NFR-01 con 20 RPS durante 10 minutos
9492072 feat(medicion): medir NFR con carga, concurrencia y fallos LLM (C12)
9b142c4 feat(skills): anadir bdd-pytest-sync y cobertura Must de escenarios
eb66084 feat(arch): agregar skill arch-guard y cerrar brechas B2/B3/B5/B6
6210761 feat(informes): PDF inmutable del donante y pantallas mínimas C9
a57ffd6 feat(mcp): exponer cinco herramientas y flujo de agente que solo propone
3f461f5 feat(modelo): actualizar modelo a gemini-3.5-flash-lite en documentación y pruebas
cabfa11 feat(normativa): RAG versionado con citas verificables y SinFundamento
b8f3c17 feat(asistencia-ia): extraccion Gemini y propuesta sin confirmar
5e0b86f feat(api): implementar casos de uso centrales C5
ba5dbc4 feat(domain): implementar modelo DDD y persistencia de los seis contextos
f3da4cf feat(e2): esqueleto ejecutable con API, MCP y stack Docker
b5b3f66 docs(e2): planificar prototipo FinancIA y contratos del Entregable 2
6b3a0f7 docs(e2): elevar constitucion a 1.1.0 y especificar prototipo 007
6ad70db Entregable 1: especificación SDD/BDD de FinancIA
```

Árbol de trabajo antes de empezar: limpio.

Verificaciones de la misión (ejecutadas dos veces: al inicio y al cierre):

```text
pytest -q
113 passed, 1 skipped, 1 warning in 25.26s
SKIPPED [1] tests\integration\test_c6_llm_real.py:48: Prueba real desactivada: requiere RUN_LLM_TESTS=1 y GEMINI_API_KEY con cuota.
exit=0

arch_guard.py
[B1] Violaciones: 0 · [B2] Violaciones: 0 · [B3] Violaciones: 0
[B4] Violaciones: 0 · [B5] Violaciones: 0 · [B6] Violaciones: 0
OK: 0 violaciones de arquitectura.
exit=0

bdd_pytest_sync.py --strict
Escenarios: 42 (Must 24, con prueba directa 24) | Pruebas: 113 (trazadas 113, huérfanas 0)
[E3] Requisitos con escenarios pero sin prueba: 7 (NFR-08, NFR-09, NFR-01, NFR-02, NFR-03, NFR-04, NFR-07)
Cobertura Must: 24/24 (100%)
OK: todos los escenarios Must tienen prueba directa.
exit=0

rtm_audit.py (sin --write)
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
exit=0
```

Hallazgos de la auditoría que no bloquean las verificaciones pero sí el informe: la búsqueda `git grep` no encuentra `LangGraph` en el E1; `ROW LEVEL` y `CREATE POLICY` no aparecen en `src/` ni en `infra/`; `published_at` solo se referencia en `models.py`; ningún test carga `.feature`. Todos están documentados en `docs/e2/06-limitaciones.md`.

## 2. Arranque en tres comandos

```text
docker compose up -d --build        → código 0; db, api, mcp y web en estado healthy
GET http://localhost:8000/health    → {"estado":"ok"}
GET http://localhost:8000/ready     → {"estado":"listo","baseDatos":"ok","pgvector":"ok"}
GET http://localhost:8080/          → 200
.venv\Scripts\python.exe scripts\seed.py → código 0
  organizacion_id: 11111111-1111-1111-1111-111111111111
  donantes: 3 | convenios: 5 | rubros: 8 | gastos: 11
```

`docker compose exec -T api python scripts/seed.py` falla con `Connect call failed ('127.0.0.1', 5432)` porque `scripts/seed.py:110` reemplaza `@db:` por `@localhost:`. Se documentó como L-05.

## 3. Figuras

Renderizado con mermaid.ink (`https://mermaid.ink/img/<base64>`). Node.js no está instalado, así que `npx @mermaid-js/mermaid-cli` no se ejecutó. El endpoint devolvió JPEG y rechazó los parámetros `type` y `scale` (HTTP 400). El JPEG se convirtió a PNG con System.Drawing.

| Figura | Archivo | Firma | Ancho × alto |
| :-: | :--- | :--- | :--- |
| 1 | `docs/e2/assets/fig-01-contextos.png` | PNG (89 50 4E 47) | 1447 × 479 |
| 2 | `docs/e2/assets/fig-02-contenedores.png` | PNG | 1904 × 328 |
| 3 | `docs/e2/assets/fig-03-er.png` | PNG | 1758 × 2842 |
| 4 | `docs/e2/assets/fig-04-secuencia-confirmacion.png` | PNG | 1904 × 1342 |
| 5 | `docs/e2/assets/fig-05-secuencia-extraccion.png` | PNG | 1904 × 1251 |
| 6 | `docs/e2/assets/fig-06-secuencia-consulta.png` | PNG | 1904 × 1193 |

Las fuentes `.mmd` están en la misma carpeta. Se revisaron visualmente las figuras 4, 5 y 6 para confirmar que no son páginas de error.

## 4. Build y verificación

Plantilla de estilos:

```text
.venv\Scripts\python.exe scripts\build_reporte.py --reference
Generado docs\e2\reference.docx
```

Build:

```text
.venv\Scripts\python.exe scripts\build_reporte.py
Generado grupo-3-e2.docx desde docs\e2\reporte.md
Tablas formateadas: 18; avisos de pypandoc: 0
exit=0
```

Verificación (`--verificar`):

```text
== Secciones (palabras)
  00-portada.md              30
  01-equipo.md              266
  02-resumen.md             558
  03-arquitectura.md       1507
  04-diseno.md             1545
  05-construccion.md       1303
  06-limitaciones.md       1640
  07-fuentes.md             658
  TOTAL DEL DOCUMENTO      7507
== Figuras referenciadas: 6 de 6 existen (assets/fig-01 a fig-06)
== Conversión de verificación: avisos de pypandoc = 0
== Títulos de nivel 1 (en orden)
  1. Equipo del Grupo 3 · 2. Resumen de FinancIA · 3. Arquitectura · 4. Diseño
  5. Construcción · 6. Limitaciones · Fuentes y anexos
== Página: 21.0 x 29.7 cm, margen izquierdo 2.5 cm
== Tabla de contenido: campo presente
== Figuras embebidas (SHA-256 idéntico al del archivo fuente): 6 de 6
== Tablas: 18; filas sin cantSplit: 0 de 176
== Resultado: CORRECTO
exit=0
```

Comprobaciones XML adicionales (`word/document.xml`, `word/footer*.xml`, `word/header*.xml`):

- Pie de página por defecto con campo `PAGE`; pie de la primera página vacío; encabezados vacíos; `titlePg` activo.
- Campo `TOC \o "1-2" \h \z \u` presente, sin `updateFields` (la actualización la hace la persona con F9).
- 6 párrafos de estilo `Figura`, cada uno con una imagen; 6 párrafos de estilo `Pie de figura`.
- 6 medios embebidos (`word/media/*.png`).

Lint del script:

```text
.venv\Scripts\ruff.exe check scripts\build_reporte.py
All checks passed!
```

## 5. Límites de esta verificación

- No se ha abierto el documento en Word. Los números de página no se han confirmado: la estimación de páginas la hace la persona al abrir el archivo.
- La tabla de contenido queda vacía hasta que se pulse F9 en Word.
- El documento tiene 7.507 palabras, por debajo del orden de 8.000 a 9.000 que indicó la misión. No se rellenó el texto con contenido sin evidencia.
- `npm test` y `npm run build` no se ejecutaron (Node.js ausente).

## 6. Pendientes entregados a la persona

Ver `docs/e2/CHECKLIST-MAQUETACION.md`: usuarios de GitHub de los cuatro integrantes en blanco en `01-equipo.md`, correos institucionales no incluidos por decisión del equipo, membrete sin nombres de profesores, y las discrepancias de `DECISIONES.md`, `research.md`, `tasks.md` y `nfr-mediciones.md`.
