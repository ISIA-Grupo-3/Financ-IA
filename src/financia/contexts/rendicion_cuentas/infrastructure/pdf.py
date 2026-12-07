"""Generador PDF de Informes de ejecución con ReportLab (RF-11).

El PDF es inmutable: se genera una sola vez al emitir el Informe y su SHA-256
se guarda en `rendicion.informes_ejecucion.hash_pdf` (INV-INF-01). El cuerpo
incluye la huella SHA-256 del contenido de negocio y la fecha de emisión para
que el donante pueda contrastar el documento con la base.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from uuid import UUID

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from financia.contexts.rendicion_cuentas.application.ports import SaldoFuente
from financia.contexts.rendicion_cuentas.domain.dinero import Dinero
from financia.contexts.rendicion_cuentas.domain.linea_informe import LineaInforme
from financia.shared.domain.nit import NIT

_AZUL = colors.HexColor("#1F3A5F")
_CLARO = colors.HexColor("#E8EEF7")


def _dinero(valor: Dinero | Decimal | str) -> str:
    """Formatea COP con separador de miles y coma decimal."""

    if isinstance(valor, Dinero):
        valor = valor.como_decimal()
    numero = Decimal(str(valor)).quantize(Decimal("0.01"))
    entero, decimales = f"{numero:.2f}".split(".")
    signo = "-" if entero.startswith("-") else ""
    entero = entero.lstrip("-")
    grupos = f"{int(entero):,}".replace(",", ".")
    return f"{signo}{grupos},{decimales}"


def _porcentaje(valor: Decimal) -> str:
    return f"{(valor * 100):.2f}".replace(".", ",") + " %"


class ReportLabPdfInforme:
    """Adaptador `PdfInformePort` que produce un PDF A4 verificable."""

    def generar(
        self,
        *,
        informe_id: UUID,
        organizacion_id: UUID,
        convenio_id: UUID,
        convenio_nombre: str,
        esal_nombre: str,
        donante_nombre: str,
        donante_nit: NIT,
        convenio_monto: Dinero,
        porcentaje_administrativo: Decimal,
        ejecutado_administrativo: Dinero,
        fecha_corte: date,
        emitido_at: datetime,
        hash_contenido: str,
        lineas: tuple[LineaInforme, ...],
        saldos: tuple[SaldoFuente, ...],
        total: Dinero,
    ) -> bytes:
        buffer = BytesIO()
        documento = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=16 * mm,
            rightMargin=16 * mm,
            topMargin=16 * mm,
            bottomMargin=20 * mm,
            title=f"Informe de ejecución {informe_id}",
            author="FinancIA",
            subject=f"Convenio {convenio_nombre}",
        )
        estilos = getSampleStyleSheet()
        pequeno = ParagraphStyle(
            "Pequeno",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=7,
            leading=9,
        )
        celda = ParagraphStyle(
            "Celda",
            parent=pequeno,
            fontSize=7.5,
            leading=9.5,
        )
        elementos: list = [
            Paragraph("Informe de ejecución para el donante", estilos["Title"]),
            Spacer(1, 3 * mm),
        ]

        cabecera = [
            ["ESAL", esal_nombre],
            ["Convenio", f"{convenio_nombre} (ID {convenio_id})"],
            ["Donante", f"{donante_nombre} - NIT {donante_nit}"],
            ["Monto del convenio", f"COP {_dinero(convenio_monto)}"],
            ["Fecha de corte", fecha_corte.isoformat()],
            ["Fecha de emisión", emitido_at.isoformat()],
            ["Informe", str(informe_id)],
        ]
        tabla_cabecera = Table(cabecera, colWidths=[38 * mm, 138 * mm])
        tabla_cabecera.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), _CLARO),
                    ("TEXTCOLOR", (0, 0), (0, -1), _AZUL),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elementos.extend(
            [
                tabla_cabecera,
                Spacer(1, 6 * mm),
                Paragraph("Gastos confirmados incluidos", estilos["Heading2"]),
                Paragraph(
                    "Solo se incluyen Gastos confirmados con fecha de soporte "
                    "igual o anterior a la fecha de corte; los Gastos anulados "
                    "no suman.",
                    estilos["Italic"],
                ),
                Spacer(1, 2 * mm),
            ]
        )

        indice_saldos = {saldo.rubro_id: saldo for saldo in saldos}
        datos_lineas = [
            [
                Paragraph("<b>Fecha</b>", celda),
                Paragraph("<b>Proveedor</b>", celda),
                Paragraph("<b>Soporte</b>", celda),
                Paragraph("<b>Rubro</b>", celda),
                Paragraph('<b align="right">Valor COP</b>', celda),
            ]
        ]
        if not lineas:
            datos_lineas.append(
                [
                    Paragraph("Sin gastos confirmados en el periodo.", celda),
                    "",
                    "",
                    "",
                    "",
                ]
            )
        for linea in lineas:
            saldo = indice_saldos.get(linea.rubro_id)
            rubro = (
                f"{saldo.codigo} - {saldo.nombre}"
                if saldo is not None
                else str(linea.rubro_id)
            )
            soporte = (
                f"{linea.soporte_nombre_archivo}<br/>"
                f"<font size=6>SHA-256 {linea.soporte_hash_sha256[:16]}...</font>"
            )
            datos_lineas.append(
                [
                    linea.fecha_soporte.isoformat(),
                    Paragraph(linea.proveedor_nombre, celda),
                    Paragraph(soporte, celda),
                    Paragraph(rubro, celda),
                    Paragraph(
                        f'<b>{_dinero(linea.valor)}</b>', celda
                    ),
                ]
            )
        datos_lineas.append(
            [
                "",
                "",
                "",
                Paragraph("<b>TOTAL</b>", celda),
                Paragraph(f"<b>{_dinero(total)}</b>", celda),
            ]
        )
        tabla_lineas = Table(
            datos_lineas,
            colWidths=[22 * mm, 46 * mm, 48 * mm, 38 * mm, 26 * mm],
            repeatRows=1,
        )
        tabla_lineas.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _CLARO),
                    ("TEXTCOLOR", (0, 0), (-1, 0), _AZUL),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ]
            )
        )
        elementos.extend(
            [
                tabla_lineas,
                Spacer(1, 7 * mm),
                Paragraph("Totales por rubro", estilos["Heading2"]),
            ]
        )

        acumulado: dict[UUID, Decimal] = {}
        conteo: dict[UUID, int] = {}
        for linea in lineas:
            acumulado[linea.rubro_id] = acumulado.get(
                linea.rubro_id, Decimal("0.00")
            ) + linea.valor.como_decimal()
            conteo[linea.rubro_id] = conteo.get(linea.rubro_id, 0) + 1
        datos_totales = [
            ["Código", "Rubro", "Líneas", "Total ejecutado COP"]
        ]
        for saldo in saldos:
            datos_totales.append(
                [
                    saldo.codigo,
                    saldo.nombre,
                    str(conteo.get(saldo.rubro_id, 0)),
                    _dinero(acumulado.get(saldo.rubro_id, Decimal("0.00"))),
                ]
            )
        datos_totales.append(["", "TOTAL", str(len(lineas)), _dinero(total)])
        tabla_totales = Table(
            datos_totales,
            colWidths=[24 * mm, 72 * mm, 22 * mm, 56 * mm],
            repeatRows=1,
        )
        tabla_totales.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _CLARO),
                    ("TEXTCOLOR", (0, 0), (-1, 0), _AZUL),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ]
            )
        )
        elementos.extend(
            [
                tabla_totales,
                Spacer(1, 7 * mm),
                Paragraph(
                    "Tope, ejecutado y saldo disponible por rubro",
                    estilos["Heading2"],
                ),
            ]
        )

        datos_saldos = [
            [
                "Código",
                "Rubro",
                "Tope COP",
                "Ejecutado COP",
                "Saldo COP",
            ]
        ]
        for saldo in saldos:
            datos_saldos.append(
                [
                    saldo.codigo,
                    saldo.nombre,
                    _dinero(saldo.tope),
                    _dinero(saldo.ejecutado_hasta_corte),
                    _dinero(saldo.saldo_disponible),
                ]
            )
        tabla_saldos = Table(
            datos_saldos,
            colWidths=[22 * mm, 66 * mm, 30 * mm, 30 * mm, 30 * mm],
            repeatRows=1,
        )
        tabla_saldos.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), _CLARO),
                    ("TEXTCOLOR", (0, 0), (-1, 0), _AZUL),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ]
            )
        )
        elementos.extend(
            [
                tabla_saldos,
                Spacer(1, 7 * mm),
                Paragraph("Gastos administrativos", estilos["Heading2"]),
            ]
        )

        monto = convenio_monto.como_decimal()
        porcentaje_ejecutado = (
            (ejecutado_administrativo.como_decimal() / monto * 100)
            if monto > 0
            else Decimal("0.00")
        )
        limite = (monto * porcentaje_administrativo).quantize(
            Decimal("0.01")
        )
        porcentaje_ejecutado_texto = (
            f"{porcentaje_ejecutado:.2f}".replace(".", ",") + " %"
        )
        elementos.extend(
            [
                Paragraph(
                    "Porcentaje administrativo pactado: "
                    f"<b>{_porcentaje(porcentaje_administrativo)}</b> del "
                    f"monto del convenio (límite COP {_dinero(limite)}).",
                    pequeno,
                ),
                Paragraph(
                    "Gastos administrativos ejecutados a la fecha de corte: "
                    f"<b>COP {_dinero(ejecutado_administrativo)}</b>, "
                    "equivalentes al "
                    f"<b>{porcentaje_ejecutado_texto}</b> del monto del "
                    "convenio.",
                    pequeno,
                ),
                Spacer(1, 4 * mm),
                Paragraph(
                    "Documento generado automáticamente por FinancIA. Las "
                    "respuestas normativas del asistente son orientativas y no "
                    "constituyen concepto jurídico (SUP-03).",
                    estilos["Italic"],
                ),
                Spacer(1, 3 * mm),
                Paragraph(
                    "Hash del contenido (SHA-256): "
                    f"<font size=6>{hash_contenido}</font>",
                    pequeno,
                ),
                Paragraph(
                    f"Organización: {organizacion_id} - Convenio: "
                    f"{convenio_id}",
                    pequeno,
                ),
            ]
        )

        def pie(lienzo, doc) -> None:  # type: ignore[no-untyped-def]
            lienzo.saveState()
            lienzo.setStrokeColor(colors.grey)
            lienzo.setLineWidth(0.25)
            lienzo.line(
                16 * mm,
                16 * mm,
                A4[0] - 16 * mm,
                16 * mm,
            )
            lienzo.setFont("Helvetica", 6.5)
            lienzo.setFillColor(colors.grey)
            lienzo.drawString(
                16 * mm,
                11 * mm,
                f"SHA-256 contenido: {hash_contenido}",
            )
            lienzo.drawRightString(
                A4[0] - 16 * mm,
                11 * mm,
                f"Emitido {emitido_at.isoformat()} - Página {doc.page}",
            )
            lienzo.restoreState()

        documento.build(
            elementos,
            onFirstPage=pie,
            onLaterPages=pie,
        )
        return buffer.getvalue()
