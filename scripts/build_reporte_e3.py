"""Consolida el informe del Entregable 3 en grupo-3-e3.docx.

Modos:
  python scripts/build_reporte_e3.py             convierte docs/e3/grupo-3-e3.md a .docx
  python scripts/build_reporte_e3.py --verificar  comprueba títulos, palabras y páginas

No genera PDF, no invoca Word ni LibreOffice. La exportación a PDF la hace
una persona (límite del curso: máximo 25 páginas).
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

import pypandoc
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

RAIZ = Path(__file__).resolve().parents[1]
E3 = RAIZ / "docs" / "e3"
INFORME = E3 / "grupo-3-e3.md"
REFERENCE = RAIZ / "docs" / "e2" / "reference.docx"
SALIDA = RAIZ / "grupo-3-e3.docx"

TITULOS_H1 = (
    "1. Equipo y roles",
    "2. Resumen de evolución y estado final",
    "3. Estrategia de pruebas y pipeline de evals",
    "4. Modelado de amenazas y seguridad",
    "5. Construcción asistida por IA y revisión humana",
    "6. Balance final, limitaciones y lecciones",
    "Fuentes",
)
# Los [PENDIENTE] son intencionales: el equipo rellena los datos personales
# antes de exportar a PDF. Se reportan, no se tratan como error.
PENDIENTE = re.compile(r"\[PENDIENTE[^\]]*\]")
PROHIBIDOS = re.compile(r"\bTODO\b|\bFIXME\b|\bTBD\b|\[NEEDS CLARIFICATION\]")
RUTA_LOCAL = re.compile(r"[A-Za-z]:\\|/home/[a-z]|/Users/[a-z]")
PALABRAS_POR_PAGINA = 420  # estimación con tablas a 9 pt (E2: 5.780 ≈ 16-18)


def contar_palabras(md: str) -> int:
    limpio = re.sub(r"```\{=openxml\}.*?```", " ", md, flags=re.S)
    limpio = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", limpio)
    return sum(1 for token in limpio.split() if re.search(r"\w", token))


def titulos_h1(md: str) -> list[str]:
    return [
        linea.lstrip("#").strip()
        for linea in md.splitlines()
        if linea.startswith("# ")
    ]


def verificar(md: str) -> int:
    errores: list[str] = []
    titulos = titulos_h1(md)
    for esperado in TITULOS_H1:
        if esperado not in titulos:
            errores.append(f"falta el título H1 exacto: {esperado}")
    for titulo in titulos:
        if titulo not in TITULOS_H1:
            errores.append(f"título H1 no previsto: {titulo}")
    for coincidencia in PROHIBIDOS.finditer(md):
        errores.append(f"marcador prohibido: {coincidencia.group(0)}")
    for coincidencia in RUTA_LOCAL.finditer(md):
        errores.append(f"ruta local absoluta: {coincidencia.group(0)}")

    palabras = contar_palabras(md)
    paginas_estimadas = palabras / PALABRAS_POR_PAGINA
    pendientes = PENDIENTE.findall(md)

    print(f"Palabras: {palabras}")
    print(f"Páginas estimadas: {paginas_estimadas:.1f} (límite del curso: 25)")
    print(f"Títulos H1: {len(titulos)} en orden esperado: "
          f"{'sí' if not errores else 'no'}")
    print(f"Placeholders [PENDIENTE] por rellenar: {len(pendientes)}")
    for pendiente in pendientes:
        print(f"  - {pendiente}")
    if errores:
        for error in errores:
            print(f"ERROR: {error}")
        return 1
    if paginas_estimadas > 25:
        print("ERROR: estimación por encima del límite de 25 páginas")
        return 1
    print("CORRECTO: títulos exactos, sin marcadores prohibidos y dentro "
          "del límite de páginas.")
    return 0


class _Avisos(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.mensajes: list[str] = []

    def emit(self, registro: logging.LogRecord) -> None:
        self.mensajes.append(registro.getMessage())


def convertir() -> int:
    if not INFORME.is_file():
        sys.exit(f"Falta {INFORME}")

    extra_args = [f"--resource-path={E3}"]
    if REFERENCE.is_file():
        extra_args.append(f"--reference-doc={REFERENCE}")
    else:
        print("Nota: sin plantilla reference.docx; se usa el estilo por "
              "defecto de pandoc (el equipo aplica su plantilla en Word).")

    avisos = _Avisos()
    registrador = logging.getLogger("pypandoc")
    registrador.addHandler(avisos)
    try:
        pypandoc.convert_file(
            str(INFORME),
            "docx",
            format="markdown",
            outputfile=str(SALIDA),
            extra_args=extra_args,
        )
    finally:
        registrador.removeHandler(avisos)
    for mensaje in avisos.mensajes:
        print(f"AVISO pypandoc: {mensaje}")

    _formatear_tablas(SALIDA)
    print(f"Generado {SALIDA.relative_to(RAIZ)} "
          f"({SALIDA.stat().st_size} bytes).")
    print("La exportación a PDF la hace el equipo (máximo 25 páginas).")
    return 0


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


def _formatear_tablas(ruta: Path) -> int:
    doc = Document(str(ruta))
    for tabla in doc.tables:
        tbl_pr = tabla._tbl.tblPr
        for previo in tbl_pr.findall(qn("w:tblBorders")):
            tbl_pr.remove(previo)
        tbl_pr.append(_bordes())
        for indice, fila in enumerate(tabla.rows):
            tr_pr = fila._tr.get_or_add_trPr()
            if tr_pr.find(qn("w:cantSplit")) is None:
                tr_pr.append(OxmlElement("w:cantSplit"))
            if indice == 0 and tr_pr.find(qn("w:tblHeader")) is None:
                tr_pr.append(OxmlElement("w:tblHeader"))
            for celda in fila.cells:
                if indice == 0:
                    sombra = OxmlElement("w:shd")
                    sombra.set(qn("w:val"), "clear")
                    sombra.set(qn("w:color"), "auto")
                    sombra.set(qn("w:fill"), "D9E2F3")
                    celda._tc.get_or_add_tcPr().append(sombra)
                for parrafo in celda.paragraphs:
                    parrafo.paragraph_format.space_before = Pt(1)
                    parrafo.paragraph_format.space_after = Pt(1)
                    for run in parrafo.runs:
                        run.font.size = Pt(9)
                        if indice == 0:
                            run.font.bold = True
    doc.core_properties.title = "FinancIA — Entregable 3, Grupo 3"
    doc.core_properties.author = "Grupo 3, ISIA 2026-II"
    doc.core_properties.subject = (
        "Pruebas, evals, seguridad y control sobre la IA"
    )
    doc.save(str(ruta))
    return len(doc.tables)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verificar", action="store_true")
    args = parser.parse_args()

    if args.verificar:
        return verificar(INFORME.read_text(encoding="utf-8"))
    return convertir()


if __name__ == "__main__":
    raise SystemExit(main())
