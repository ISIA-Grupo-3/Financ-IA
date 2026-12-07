# PL-07 — C7: consulta normativa con citas verificables

- **Fecha:** 2026-12-07
- **Modelo de la sesión:** DeepSeek V4.1 Flash 1017
- **Rama:** `entregable-2`
- **Alcance:** RF-08, RF-09, RF-10, NFR-02 y NFR-09 (base RAG).

## 1. Decisiones de frontera

- **Endpoint:** se implementó `POST /api/v1/consultas-normativas` y
  `GET /api/v1/consultas-normativas/{consultaId}`, porque el contrato
  `specs/007-prototipo-financia/contracts/openapi.yaml`, `plan.md`,
  `data-model.md` y la herramienta MCP `buscar_normativa` ya fijaban esa ruta.
  La ruta `/asistente/consulta` de la misión se trató como alias y no se creó
  un endpoint nuevo (E2-02).
- **Umbral:** se mantiene la invariante INV-NOR-01 en 0,750 exacto. La prueba
  de configurabilidad parametriza `seleccionar_por_umbral` (0,75 vs 0,90) y
  comprueba que cambia la selección; la Consulta emitida siempre usa 0,750.
- **Embeddings:** el modelo real disponible en Google AI Studio es
  `gemini-embedding-001` con 768 dimensiones; `text-embedding-004` devuelve 404
  en esta cuenta. Se configuró `EMBEDDING_MODEL` y `EMBEDDING_DIMENSIONS=768`.
- **Tabla:** `corpus_fragmentos` de la misión se materializa en
  `normativa.fragmentos` (modelo y contrato ya existentes), con
  `vector(768)` e índice HNSW `vector_cosine_ops`.
- **Página:** `data-model.md` solo tiene `fragmentos.seccion`; la página se
  conserva dentro de `seccion` con el formato `…; p. N`.

## 2. Corpus versionado

Tres documentos en `corpus/`, versión 1, con frontmatter y metadatos por
fragmento (`documento`, `version`, `articulo`, `seccion`, `pagina`):

| Documento | Fragmentos | Fuente |
| :--- | :---: | :--- |
| Estatuto Tributario — Artículo 19 | 1 | `https://estatuto.co/19` |
| Estatuto Tributario — Arts. 356-2, 356-3 y 364-5 | 3 | `https://estatuto.co/356-2`, `356-3`, `364-5` |
| Guía DIAN — Trámite del RTE (Resolución 227 de 2025, Capítulo 6) | 4 | `https://normograma.dian.gov.co/dian/compilacion/docs/resolucion_dian_0227_2025.htm` |

Cada versión es inmutable. Reingerir el mismo hash es idempotente; cambiar el
contenido sin subir `version` se rechaza (`INV-DOC-01`).

## 3. Ingesta real e idempotencia

```text
$ .venv\Scripts\python.exe scripts/ingest_corpus.py
2026-12-07 11:20:09 [info     ] ingesta_corpus                 degradado=False documentos_nuevos=3 documentos_omitidos=0 fragmentos_indexados=8
Ingesta de corpus completada:
  documentos_nuevos: 3
  documentos_omitidos: 0
  fragmentos_indexados: 8
  degradado: False

$ .venv\Scripts\python.exe scripts/ingest_corpus.py
2026-12-07 11:20:17 [info     ] ingesta_corpus                 degradado=False documentos_nuevos=0 documentos_omitidos=3 fragmentos_indexados=0
Ingesta de corpus completada:
  documentos_nuevos: 0
  documentos_omitidos: 3
  fragmentos_indexados: 0
  degradado: False
```

La degradación a búsqueda léxica se prueba con `EMBEDDING_MODE=simulated` y con
un proveedor que falla; el evento `rag_degradado` queda en el log estructurado y
la respuesta HTTP expone `X-Recuperacion: lexica`.

## 4. Corrida manual real (3 preguntas × 3 repeticiones)

Comando:

```text
.venv\Scripts\python.exe scripts/rag/consultas_demo.py --repeticiones 3
```

Salida completa en `evidence/e2/pl-07-consultas.json` (UTF-8). Resumen real:

```json
{
  "muestras": 9,
  "p50TotalMs": 3668.18,
  "p95TotalMs": 4285.42,
  "p95RecuperacionMs": 1433.51,
  "p95GeneracionMs": 2851.91
}
```

Las 9 consultas fueron `Fundamentada` con al menos una Cita. Ejemplos:

- “¿Qué entidades sin ánimo de lucro pueden solicitar la calificación al
  régimen tributario especial?” → mejor puntaje **0,8205**; citas:
  Estatuto Tributario — Artículo 19, versión 1, Art. 19; Estatuto Tributario
  — Arts. 356-2/356-3/364-5, versión 1, Art. 356-2; Guía DIAN, versión 1,
  Art. 1.1.6.1.
- “¿Cómo actualizan anualmente su calificación de contribuyentes del régimen
  tributario especial en el RUT?” → mejor puntaje **0,7952**; cita:
  Estatuto Tributario — Arts. 356-2/356-3/364-5, versión 1, Art. 356-3.
- “¿Qué entidades deben registrarse en el aplicativo web que señale la DIAN
  para ser calificadas en el régimen tributario especial?” → mejor puntaje
  **0,8199**; citas: Art. 356-2, Art. 364-5 y Guía DIAN Art. 1.1.6.4, todos
  versión 1.

P95 total **4.285,42 ms**, por debajo del P95 de 6.000 ms de NFR-02.

## 5. Fuera del corpus con embeddings reales

Evidencia en `evidence/e2/pl-07-fuera-corpus.json`:

| Pregunta | Mejor puntaje | Estado | Citas |
| :--- | ---: | :--- | :---: |
| ¿Cómo se calcula el IVA en un restaurante? | 0,5406 | SinFundamento | 0 |
| ¿Cuál es la sanción por no declarar renta de personas naturales? | 0,6270 | SinFundamento | 0 |
| ¿Qué requisitos exige la DIAN para importar mercancías? | 0,6835 | SinFundamento | 0 |
| ¿Cómo se solicita la devolución del saldo a favor del IVA? | 0,5770 | SinFundamento | 0 |

Ninguna respuesta `SinFundamento` incluye citas ni conclusión normativa
(INV-NOR-01).

## 6. Verificación automatizada

```text
$ .venv\Scripts\python.exe -m pytest -q
........................s............................................... [ 75%]
........................                                                 [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  ... StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
96 passed, 1 skipped, 1 warning in 20.70s
```

```text
$ .venv\Scripts\python.exe -m ruff check src tests scripts
All checks passed!
```

```text
$ .venv\Scripts\python.exe .claude/skills/rtm-audit/scripts/rtm_audit.py --write
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
RTM regenerada: docs/specs/rtm.csv y docs/specs/rtm.md
```

Pruebas C7 añadidas:

- 10 preguntas dentro del corpus: `Fundamentada`, puntaje > 0,75 y al menos una
  Cita con documento, versión, artículo/sección y fragmento.
- 4 preguntas fuera del corpus: `SinFundamento`, cero citas, mensaje sin
  conclusión normativa.
- Versionado: tras publicar la versión 2, la Cita original conserva
  `version_documento=1` y su snapshot `fragmento_texto`; la misma versión con
  otro hash se rechaza.
- Corpus ingerido sin embeddings: si la consulta vectorial queda vacía por
  vectores nulos, se degrada a léxico y se registra
  `corpus_sin_embeddings`; no se devuelve `SinFundamento` por un fallo de
  ingesta.
- Umbral configurable: `seleccionar_por_umbral` cambia entre 0,75 y 0,90; el
  borde exacto 0,75 no fundamenta.
- Endpoint: JSON por defecto, SSE opcional (`stream=true`) y cabeceras de
  latencia por etapa.
- Vector: recuperación coseno sobre `vector(768)` con índice pgvector.
