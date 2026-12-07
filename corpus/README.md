# Corpus normativo

Corpus curado y versionado de Asesoría Normativa (US5, RF-08/RF-09/RF-10).
Cada archivo Markdown es un documento fuente de una versión concreta.

## Documentos

| Archivo | Documento | Versión | Fuente |
| :--- | :--- | :---: | :--- |
| `estatuto_tributario_art_19.md` | Estatuto Tributario — Artículo 19 | 1 | `https://estatuto.co/19` |
| `estatuto_tributario_arts_356-2_356-3_364-5.md` | Estatuto Tributario — Artículos 356-2, 356-3 y 364-5 | 1 | `https://estatuto.co/356-2`, `https://estatuto.co/356-3`, `https://estatuto.co/364-5` |
| `guia_dian_sie_rte.md` | Guía DIAN — Trámite del RTE (Resolución 227 de 2025, Capítulo 6) | 1 | `https://normograma.dian.gov.co/dian/compilacion/docs/resolucion_dian_0227_2025.htm` |

Las páginas de los fragmentos corresponden a la compilación en texto de este
repositorio, no a la paginación del PDF o del sitio oficial.

## Formato

Cada archivo tiene un frontmatter YAML con `documento`, `version`,
`tipo_fuente`, `vigente_desde` y `fuente`. Cada sección `##` es un fragmento y
lleva un bloque YAML con `articulo`, `seccion` y `pagina`. El ingestor hace
chunking por artículo o sección y calcula el SHA-256 del archivo.

## Versionado (RF-10, INV-DOC-01)

- Una versión publicada es inmutable.
- Para cambiar el texto se crea un archivo con la misma `documento` y una
  `version` mayor; las citas anteriores conservan su `version_documento` y el
  snapshot `fragmento_texto`.
- Reingerir el mismo archivo y la misma versión es idempotente. Reingerir la
  misma versión con otro contenido se rechaza para no romper INV-DOC-01.
