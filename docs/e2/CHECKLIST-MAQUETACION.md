# Checklist de maquetación del Entregable 2

Para la persona que revisa y exporta. El Word `grupo-3-e2.docx` se genera con `scripts/build_reporte.py`. El PDF lo exporta el equipo desde Word; el repositorio no genera PDF.

## Datos que el equipo debe completar antes de exportar

- [ ] Sección 1, tabla de `docs/e2/01-equipo.md`: nombre completo, correo institucional y usuario de GitHub de los cuatro integrantes. Están en blanco a propósito.
- [ ] Confirmar el formato del número de grupo (`Grupo 3` o `Grupo 03`). El documento usa `Grupo 3` y el archivo `grupo-3-e2`; si cambia, hay que ajustar `01-equipo.md`, `00-portada.md` y el nombre del PDF.
- [ ] Si el membrete del E1 incluye los nombres de los profesores, añadirlos en `docs/e2/00-portada.md`. No se incluyeron porque no están verificados.

## En Word

- [ ] La portada no tiene encabezado ni pie de página, y el número de página empieza en la página 2.
- [ ] Ir a la tabla de contenido (página 2), seleccionar el campo y pulsar **F9**. Si Word no la rellena, anotarlo y eliminar el campo: el documento no depende de él.
- [ ] Confirmar que el documento tiene como máximo **21 páginas en total**: 20 de contenido más la portada. Solo Word confirma el número; la estimación del repositorio no es una medición. Si pasa de 21, recortar primero la sección 6.10 o reducir el tamaño de la figura 3.
- [ ] Revisar que ningún título quede al final de una página sin texto debajo.
- [ ] Revisar que las tablas no se partan entre páginas. Las filas están configuradas para no partirse; el encabezado debe repetirse al inicio de la página siguiente si una tabla continúa.
- [ ] Revisar el pie de cada figura (`Figura N — ...`): centrado, en cursiva, de 9 pt.
- [ ] Confirmar que las seis secciones numeradas son exactamente 1 a 6, con los títulos de la especificación, y que «Fuentes» aparece al final sin número.

## Exportación

- [ ] Exportar a PDF con el nombre `grupo-3-e2.pdf`.
- [ ] Abrir el PDF y comprobar que las figuras se ven nítidas con un zoom del 200 %. Las figuras 1, 2, 4, 5 y 6 provienen de PNG de 1.447 a 1.904 píxeles de ancho. La figura 3 (ER) tiene 1.758 × 2.842 píxeles y se muestra a 9 cm; si se lee mal, subir su ancho a 10 o 11 cm y volver a comprobar el número de páginas.

## Pendientes que no son de maquetación

- [ ] `docs/e2/DECISIONES.md` describe AD-02 con el título «Gemini 2.5 Flash» y la variable `LLM_PROVIDER`. El modelo vigente es `gemini-3.5-flash-lite` y el código usa `LLM_MODE` (`06-limitaciones.md`, 6.1).
- [ ] `specs/007-prototipo-financia/research.md` (líneas 58 y 297) y `tasks.md` (línea 242) mencionan `text-embedding-004` (6.3).
- [ ] `evidence/e2/nfr-mediciones.md` marca NFR-06 como «Cumple», pero el aviso de 1.115 ms incumple el umbral de 1.000 ms (6.4, punto 6).
- [ ] El análisis de 5 decisiones clave usa AD-01, AD-02, AD-05, AD-06 y AD-07. AD-03 y AD-04 quedan en `DECISIONES.md`.
