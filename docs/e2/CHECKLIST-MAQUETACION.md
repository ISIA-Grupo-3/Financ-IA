# Checklist de maquetación del Entregable 2

Este checklist es para la persona que revisa y exporta el documento. El archivo `grupo-3-e2.docx` se genera con `scripts/build_reporte.py`; no se exporta a PDF desde el repositorio.

## Antes de abrir el Word

- [ ] Confirmar que `grupo-3-e2.docx` está en la raíz del repositorio y que su fecha corresponde al último `python scripts\build_reporte.py`.
- [ ] Completar los usuarios de GitHub de los cuatro integrantes en la tabla de `docs/e2/01-equipo.md` (dejados en blanco a propósito).
- [ ] Añadir los correos institucionales si el equipo decide incluirlos. No están en el documento (decisión del equipo).
- [ ] Si el membrete del E1 incluye los nombres de los profesores, añadirlos en `docs/e2/00-portada.md`. No se han incluido porque no están verificados.

## En Word

- [ ] Abrir `grupo-3-e2.docx` y confirmar que la portada no tiene encabezado ni pie de página.
- [ ] Ir a la tabla de contenido (página 2), seleccionar el campo y pulsar **F9**. Si Word no la rellena, anotarlo aquí y eliminar el campo: el documento no depende de él.
- [ ] Revisar que ningún título de sección quede al final de una página sin texto debajo (viudas de títulos).
- [ ] Revisar que las tablas no se partan entre páginas. Las filas están configuradas para no partirse, pero el encabezado de cada tabla debe aparecer al inicio de la página siguiente si la tabla continúa.
- [ ] Revisar el pie de figura de cada una de las seis figuras (`Figura N — ...`): debe ir centrado, en cursiva y de 9 pt.
- [ ] Confirmar que el documento no pasa de 20 páginas. El número de páginas solo se confirma aquí; no se ha estimado en el repositorio.

## Exportación

- [ ] Exportar el documento como PDF con el nombre exacto `grupo-3-e2.pdf`.
- [ ] Abrir el PDF y verificar que las figuras se ven nítidas con zoom del 200 %. Las figuras 1, 2, 4, 5 y 6 provienen de imágenes de 1.447 a 1.904 píxeles de ancho; la figura 3 (ER) tiene 1.758 × 2.842 píxeles y se muestra a 12 cm.
- [ ] Comprobar que la última página es la hoja «Fuentes y anexos» y que no tiene número de sección.

## Pendientes conocidos que no son de maquetación

- [ ] `docs/e2/DECISIONES.md` describe AD-02 con el título «Gemini 2.5 Flash» y la variable `LLM_PROVIDER`. El modelo vigente es `gemini-3.5-flash-lite` y el código usa `LLM_MODE` (`06-limitaciones.md`, L-01).
- [ ] Revisar `specs/007-prototipo-financia/research.md` (líneas 58 y 297) y `tasks.md` (línea 242), que aún mencionan `text-embedding-004` (L-03).
- [ ] Corregir el veredicto de NFR-06 en `evidence/e2/nfr-mediciones.md`: el aviso de 1.115 ms incumple el umbral de 1.000 ms (L-04).
