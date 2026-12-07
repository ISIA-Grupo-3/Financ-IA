"""Consolida el Entregable 2 de FinancIA en grupo-3-e2.docx (C13).

Modos:
  python scripts/build_reporte.py             concatena docs/e2 y convierte a .docx
  python scripts/build_reporte.py --reference regenera docs/e2/reference.docx
  python scripts/build_reporte.py --verificar comprueba el .docx generado

No genera PDF, no invoca Word ni LibreOffice. La exportación a PDF la hace una
persona siguiendo docs/e2/CHECKLIST-MAQUETACION.md.
"""

from __future__ import annotations

import argparse
import hashlib
import logging
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import pypandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parents[1]
E2 = RAIZ / "docs" / "e2"
REFERENCE = E2 / "reference.docx"
REPORTE = E2 / "reporte.md"
SALIDA = RAIZ / "grupo-3-e2.docx"

SECCIONES = (
    "00-portada.md",
    "01-equipo.md",
    "02-resumen.md",
    "03-arquitectura.md",
    "04-diseno.md",
    "05-construccion.md",
    "06-limitaciones.md",
    "07-fuentes.md",
)
TITULOS_H1 = (
    "1. Equipo y Roles",
    "2. Resumen del Sistema y Prototipo",
    "3. Arquitectura del Sistema",
    "4. Diseño Detallado",
    "5. Construcción con IA y Revisión Humana",
    "6. Limitaciones de la IA, Hallazgos y Lecciones Aprendidas",
    "Fuentes",
)
MARCADORES = re.compile(r"\[PENDIENTE[^\]]*\]|\bTODO\b|\bFIXME\b|\bTBD\b")
RUTA_LOCAL = re.compile(r"[A-Za-z]:\\|[A-Za-z]:/Users|/home/[a-z]|/Users/[a-z]")
FIGURA = re.compile(r"!\[[^\]]*\]\((assets/[^)\s]+)\)")
PIE_FIGURA = re.compile(r"^Figura (\d+) — ", re.MULTILINE)
COLOR_TITULO = "1F3864"
COLOR_SUBTITULO = "2F5496"
COLOR_ENCABEZADO_TABLA = "D9E2F3"


def contar_palabras(md: str) -> int:
    limpio = re.sub(r"```\{=openxml\}.*?```", " ", md, flags=re.S)
    limpio = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", limpio)
    limpio = re.sub(r"^:::.*$", " ", limpio, flags=re.M)
    return sum(1 for token in limpio.split() if re.search(r"\w", token))


def concatenar() -> str:
    partes = []
    for nombre in SECCIONES:
        ruta = E2 / nombre
        if not ruta.is_file():
            sys.exit(f"Falta la sección {ruta.relative_to(RAIZ)}")
        partes.append(ruta.read_text(encoding="utf-8").rstrip())
    return "\n\n".join(partes) + "\n"


def validar(md: str) -> list[str]:
    errores = []
    for coincidencia in MARCADORES.finditer(md):
        errores.append(f"marcador pendiente: {coincidencia.group(0)}")
    for coincidencia in RUTA_LOCAL.finditer(md):
        errores.append(f"ruta local absoluta: {coincidencia.group(0)}")
    for coincidencia in FIGURA.finditer(md):
        if not (E2 / coincidencia.group(1)).is_file():
            errores.append(f"figura inexistente: {coincidencia.group(1)}")
    return errores


class _Avisos(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.mensajes: list[str] = []

    def emit(self, registro: logging.LogRecord) -> None:
        self.mensajes.append(registro.getMessage())


def convertir(origen: Path, destino: Path) -> list[str]:
    avisos = _Avisos()
    registrador = logging.getLogger("pypandoc")
    registrador.addHandler(avisos)
    try:
        pypandoc.convert_file(
            str(origen),
            "docx",
            format="markdown",
            outputfile=str(destino),
            extra_args=[
                f"--reference-doc={REFERENCE}",
                f"--resource-path={E2}",
            ],
        )
    finally:
        registrador.removeHandler(avisos)
    return avisos.mensajes


def _insertar_antes(padre, nuevo, hermanos: tuple[str, ...]) -> None:
    etiquetas = {qn(tag) for tag in hermanos}
    for hijo in padre:
        if hijo.tag in etiquetas:
            hijo.addprevious(nuevo)
            return
    padre.append(nuevo)


def _bordes() -> OxmlElement:
    bordes = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borde = OxmlElement(f"w:{lado}")
        borde.set(qn("w:val"), "single")
        borde.set(qn("w:sz"), "4")
        borde.set(qn("w:space"), "0")
        borde.set(qn("w:color"), "A6A6A6")
        bordes.append(borde)
    return bordes


def _sombrear(celda, color: str) -> None:
    tc_pr = celda._tc.get_or_add_tcPr()
    sombra = OxmlElement("w:shd")
    sombra.set(qn("w:val"), "clear")
    sombra.set(qn("w:color"), "auto")
    sombra.set(qn("w:fill"), color)
    _insertar_antes(
        tc_pr,
        sombra,
        ("w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign"),
    )


def _formatear_tabla(tabla) -> None:
    tbl_pr = tabla._tbl.tblPr
    for previo in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(previo)
    _insertar_antes(
        tbl_pr,
        _bordes(),
        ("w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook"),
    )
    for indice, fila in enumerate(tabla.rows):
        tr_pr = fila._tr.get_or_add_trPr()
        if tr_pr.find(qn("w:cantSplit")) is None:
            tr_pr.append(OxmlElement("w:cantSplit"))
        if indice == 0 and tr_pr.find(qn("w:tblHeader")) is None:
            tr_pr.append(OxmlElement("w:tblHeader"))
        for celda in fila.cells:
            if indice == 0:
                _sombrear(celda, COLOR_ENCABEZADO_TABLA)
            for parrafo in celda.paragraphs:
                parrafo.paragraph_format.space_before = Pt(1)
                parrafo.paragraph_format.space_after = Pt(1)
                for run in parrafo.runs:
                    run.font.size = Pt(9)
                    if indice == 0:
                        run.font.bold = True


def ajustar_docx(ruta: Path) -> int:
    doc = Document(str(ruta))
    for tabla in doc.tables:
        _formatear_tabla(tabla)
    doc.core_properties.title = "FinancIA — Entregable 2, Grupo 3"
    doc.core_properties.author = "Grupo 3, ISIA 2026-II"
    doc.core_properties.subject = "Prototipo funcional de FinancIA"
    doc.save(str(ruta))
    return len(doc.tables)


def _campo(parrafo, instruccion: str) -> None:
    def _run_con(elemento) -> OxmlElement:
        run = OxmlElement("w:r")
        run.append(elemento)
        parrafo._p.append(run)
        return run

    inicio = OxmlElement("w:fldChar")
    inicio.set(qn("w:fldCharType"), "begin")
    _run_con(inicio)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruccion} "
    _run_con(instr)
    separa = OxmlElement("w:fldChar")
    separa.set(qn("w:fldCharType"), "separate")
    _run_con(separa)
    texto = OxmlElement("w:t")
    texto.text = "1"
    _run_con(texto)
    fin = OxmlElement("w:fldChar")
    fin.set(qn("w:fldCharType"), "end")
    _run_con(fin)


def _fijar_fuente(estilo, nombre: str, tamano: float, **formato) -> None:
    estilo.font.name = nombre
    r_pr = estilo.element.get_or_add_rPr()
    fuentes = r_pr.get_or_add_rFonts()
    for atributo in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "csTheme"):
        fuentes.attrib.pop(qn(f"w:{atributo}"), None)
    for atributo in ("ascii", "hAnsi", "cs", "eastAsia"):
        fuentes.set(qn(f"w:{atributo}"), nombre)
    estilo.font.size = Pt(tamano)
    estilo.font.bold = formato.get("negrita", False)
    estilo.font.italic = formato.get("cursiva", False)
    color = formato.get("color")
    if color:
        estilo.font.color.rgb = RGBColor.from_string(color)
        cor = estilo.element.get_or_add_rPr().find(qn("w:color"))
        for atributo in ("themeColor", "themeShade", "themeTint"):
            cor.attrib.pop(qn(f"w:{atributo}"), None)
    if r_pr.find(qn("w:lang")) is None:
        idioma = OxmlElement("w:lang")
        idioma.set(qn("w:val"), "es-CO")
        r_pr.append(idioma)


def _estilo_parrafo(doc, nombre: str):
    try:
        return doc.styles[nombre]
    except KeyError:
        return doc.styles.add_style(nombre, WD_STYLE_TYPE.PARAGRAPH)


def _estilo_caracter(doc, nombre: str):
    try:
        return doc.styles[nombre]
    except KeyError:
        return doc.styles.add_style(nombre, WD_STYLE_TYPE.CHARACTER)


def _configurar_pagina(doc) -> None:
    seccion = doc.sections[0]
    seccion.page_width = Cm(21.0)
    seccion.page_height = Cm(29.7)
    for margen in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(seccion, margen, Cm(2.5))
    seccion.header_distance = Cm(1.25)
    seccion.footer_distance = Cm(1.25)
    seccion.different_first_page_header_footer = True

    pie = seccion.footer
    pie.is_linked_to_previous = False
    for parrafo in list(pie.paragraphs)[1:]:
        parrafo._p.getparent().remove(parrafo._p)
    numero = pie.paragraphs[0]
    numero.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _campo(numero, "PAGE")

    for zona in (seccion.header, seccion.first_page_header, seccion.first_page_footer):
        zona.is_linked_to_previous = False
        for parrafo in list(zona.paragraphs)[1:]:
            parrafo._p.getparent().remove(parrafo._p)


def _configurar_estilos(doc) -> None:
    cuerpo = {"tamano": 11}
    for nombre in ("Normal", "Body Text", "First Paragraph", "Compact"):
        estilo = _estilo_parrafo(doc, nombre)
        _fijar_fuente(estilo, "Calibri", cuerpo["tamano"])
        estilo.paragraph_format.line_spacing = 1.15
        estilo.paragraph_format.space_before = Pt(0)
        estilo.paragraph_format.space_after = Pt(6)

    titulos = {
        "Heading 1": (15, COLOR_TITULO, True, False, 18, 6),
        "Heading 2": (12.5, COLOR_SUBTITULO, True, False, 12, 4),
        "Heading 3": (11, "404040", True, True, 10, 3),
    }
    for nombre, (tamano, color, negrita, cursiva, antes, despues) in titulos.items():
        estilo = _estilo_parrafo(doc, nombre)
        _fijar_fuente(
            estilo, "Calibri", tamano, negrita=negrita, cursiva=cursiva, color=color
        )
        estilo.paragraph_format.space_before = Pt(antes)
        estilo.paragraph_format.space_after = Pt(despues)
        estilo.paragraph_format.keep_with_next = True

    pie_figura = _estilo_parrafo(doc, "Pie de figura")
    _fijar_fuente(pie_figura, "Calibri", 9, cursiva=True)
    pie_figura.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pie_figura.paragraph_format.space_before = Pt(3)
    pie_figura.paragraph_format.space_after = Pt(12)

    figura = _estilo_parrafo(doc, "Figura")
    _fijar_fuente(figura, "Calibri", 11)
    figura.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    figura.paragraph_format.space_before = Pt(6)
    figura.paragraph_format.space_after = Pt(0)
    figura.paragraph_format.keep_with_next = True

    portada_titulo = _estilo_parrafo(doc, "Portada titulo")
    _fijar_fuente(portada_titulo, "Calibri", 20, negrita=True, color=COLOR_TITULO)
    portada_titulo.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    portada_titulo.paragraph_format.space_after = Pt(12)

    portada_texto = _estilo_parrafo(doc, "Portada texto")
    _fijar_fuente(portada_texto, "Calibri", 12)
    portada_texto.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    portada_texto.paragraph_format.space_after = Pt(6)

    tabla_titulo = _estilo_parrafo(doc, "TOC Heading")
    _fijar_fuente(tabla_titulo, "Calibri", 15, negrita=True, color=COLOR_TITULO)
    tabla_titulo.paragraph_format.space_after = Pt(10)

    for nombre in ("TOC 1", "TOC 2"):
        estilo = _estilo_parrafo(doc, nombre)
        _fijar_fuente(estilo, "Calibri", 11)
        estilo.paragraph_format.space_after = Pt(2)

    for nombre in ("Source Code", "Verbatim"):
        estilo = _estilo_parrafo(doc, nombre)
        _fijar_fuente(estilo, "Consolas", 9)
        estilo.paragraph_format.space_after = Pt(0)
        estilo.paragraph_format.line_spacing = 1.0

    codigo = _estilo_caracter(doc, "Verbatim Char")
    _fijar_fuente(codigo, "Consolas", 9)


def generar_reference() -> None:
    pandoc = pypandoc.get_pandoc_path()
    base = subprocess.run(
        [pandoc, "--print-default-data-file", "reference.docx"],
        capture_output=True,
        check=True,
    ).stdout
    REFERENCE.write_bytes(base)
    doc = Document(str(REFERENCE))
    _configurar_pagina(doc)
    _configurar_estilos(doc)
    doc.save(str(REFERENCE))


def _h1(doc) -> list[str]:
    return [
        p.text.strip()
        for p in doc.paragraphs
        if p.style.name == "Heading 1" and p.text.strip()
    ]


def _media_hashes(ruta: Path) -> set[str]:
    with zipfile.ZipFile(ruta) as zona:
        return {
            hashlib.sha256(zona.read(nombre)).hexdigest()
            for nombre in zona.namelist()
            if nombre.startswith("word/media/")
        }


def verificar() -> int:
    fallos: list[str] = []
    md = REPORTE.read_text(encoding="utf-8") if REPORTE.is_file() else ""
    if not md:
        fallos.append("falta docs/e2/reporte.md; ejecute el build primero")

    print("== Secciones (palabras)")
    total = 0
    for nombre in SECCIONES:
        ruta = E2 / nombre
        if not ruta.is_file():
            fallos.append(f"falta {nombre}")
            continue
        palabras = contar_palabras(ruta.read_text(encoding="utf-8"))
        total += palabras
        print(f"  {nombre:<22} {palabras:>6}")
    print(f"  {'TOTAL DEL DOCUMENTO':<22} {total:>6}")

    print("== Figuras referenciadas")
    referencias = FIGURA.findall(md)
    for ruta_rel in referencias:
        ruta = E2 / ruta_rel
        estado = "OK" if ruta.is_file() else "FALTA"
        print(f"  {ruta_rel:<38} {estado}")
        if not ruta.is_file():
            fallos.append(f"figura inexistente: {ruta_rel}")
    pies = PIE_FIGURA.findall(md)
    if [int(n) for n in pies] != list(range(1, len(pies) + 1)):
        fallos.append(f"numeración de pies de figura incorrecta: {pies}")
    if len(pies) != len(referencias):
        fallos.append("cada figura debe tener su pie «Figura N — ...»")

    for mensaje in validar(md):
        fallos.append(mensaje)

    if not SALIDA.is_file():
        fallos.append("falta grupo-3-e2.docx; ejecute el build")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp) / "verificacion.docx"
            avisos = convertir(REPORTE, copia)
            print(f"== Conversión de verificación: avisos de pypandoc = {len(avisos)}")
            for aviso in avisos:
                fallos.append(f"aviso de pypandoc: {aviso}")
        doc = Document(str(SALIDA))
        titulos = _h1(doc)
        print("== Títulos de nivel 1")
        for titulo in titulos:
            print(f"  {titulo}")
        if tuple(titulos) != TITULOS_H1:
            fallos.append(
                f"títulos H1 esperados {TITULOS_H1}, obtenidos {tuple(titulos)}"
            )

        seccion = doc.sections[0]
        print(
            f"== Página: {seccion.page_width.cm:.1f} x "
            f"{seccion.page_height.cm:.1f} cm, margen izquierdo "
            f"{seccion.left_margin.cm:.1f} cm"
        )
        if abs(seccion.page_width.cm - 21.0) > 0.05:
            fallos.append("la página no es A4")
        if not seccion.different_first_page_header_footer:
            fallos.append("la portada no tiene pie propio")
        pie_primera = "".join(p.text for p in seccion.first_page_footer.paragraphs)
        if pie_primera.strip():
            fallos.append("el pie de la portada no está vacío")

        with zipfile.ZipFile(SALIDA) as zona:
            xml = zona.read("word/document.xml").decode("utf-8")
            pies = [n for n in zona.namelist() if n.startswith("word/footer")]
            texto_pies = "".join(zona.read(n).decode("utf-8") for n in pies)
        if "PAGE" not in texto_pies:
            fallos.append("el pie de página no contiene el campo PAGE")
        if 'TOC \\o "1-2"' not in xml:
            fallos.append("falta el campo de tabla de contenido")
        estado_toc = "presente" if "TOC" in xml else "ausente"
        print(f"== Tabla de contenido: campo {estado_toc}")

        embebidas = _media_hashes(SALIDA)
        print("== Figuras embebidas (hash SHA-256 idéntico al del archivo fuente)")
        for ruta_rel in referencias:
            ruta = E2 / ruta_rel
            if not ruta.is_file():
                continue
            digest = hashlib.sha256(ruta.read_bytes()).hexdigest()
            ok = digest in embebidas
            print(f"  {ruta_rel:<38} {'embebida' if ok else 'NO EMBEBIDA'}")
            if not ok:
                fallos.append(f"figura no embebida: {ruta_rel}")

        texto = "\n".join(p.text for p in doc.paragraphs)
        for tabla in doc.tables:
            for fila in tabla.rows:
                for celda in fila.cells:
                    texto += "\n" + celda.text
        texto += "\n" + texto_pies
        for mensaje in (m.group(0) for m in MARCADORES.finditer(texto)):
            fallos.append(f"marcador en el .docx: {mensaje}")
        for mensaje in (m.group(0) for m in RUTA_LOCAL.finditer(texto)):
            fallos.append(f"ruta local en el .docx: {mensaje}")
        filas = [fila for tabla in doc.tables for fila in tabla.rows]
        sin_corte = [
            fila
            for fila in filas
            if fila._tr.trPr is None or fila._tr.trPr.find(qn("w:cantSplit")) is None
        ]
        print(
            f"== Tablas: {len(doc.tables)}; filas sin cantSplit: "
            f"{len(sin_corte)} de {len(filas)}"
        )
        if sin_corte:
            fallos.append(
                f"{len(sin_corte)} filas de tabla pueden partirse entre páginas"
            )

    print("== Resultado:", "CORRECTO" if not fallos else f"{len(fallos)} FALLO(S)")
    for fallo in fallos:
        print(f"  - {fallo}")
    return 0 if not fallos else 1


def construir() -> int:
    md = concatenar()
    REPORTE.write_text(md, encoding="utf-8")
    errores = validar(md)
    if errores:
        for error in errores:
            print(f"ERROR: {error}")
        return 1
    avisos = convertir(REPORTE, SALIDA)
    if avisos:
        for aviso in avisos:
            print(f"AVISO pypandoc: {aviso}")
        return 1
    tablas = ajustar_docx(SALIDA)
    print(f"Generado {SALIDA.relative_to(RAIZ)} desde {REPORTE.relative_to(RAIZ)}")
    print(f"Tablas formateadas: {tablas}; avisos de pypandoc: 0")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--reference", action="store_true")
    grupo.add_argument("--verificar", action="store_true")
    args = parser.parse_args(argv)
    if args.reference:
        generar_reference()
        print(f"Generado {REFERENCE.relative_to(RAIZ)}")
        return 0
    if args.verificar:
        return verificar()
    return construir()


if __name__ == "__main__":
    raise SystemExit(main())
