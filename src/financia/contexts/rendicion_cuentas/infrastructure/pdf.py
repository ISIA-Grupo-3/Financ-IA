"""Generador PDF de Informes de ejecución con ReportLab (RF-11).

El PDF es inmutable: se genera una sola vez al emitir el Informe y su SHA-256
se guarda en `rendicion.informes_ejecucion.hash_pdf` (INV-INF-01).
"""

from __future__ import annotations

from datetime import date
from io import BytesIO
from uuid import UUID

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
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


class ReportLabPdfInforme:
    """Adaptador `PdfInformePort` que produce un PDF A4 verificable."""

    def generar(
        self,
        *,
        informe_id: UUID,
        organizacion_id: UUID,
        convenio_id: UUID,
        convenio_nombre: str,
        fecha_corte: date,
        lineas: tuple[LineaInforme, ...],
        saldos: tuple[SaldoFuente, ...],
        total: Dinero,
    ) -> bytes:
        buffer = BytesIO()
        documento = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title=f"Informe de ejecución {informe_id}",
            author="FinancIA",
        )
        estilos = getSampleStyleSheet()
        elementos = [
            Paragraph("Informe de ejecución", estilos["Title"]),
            Paragraph(
                f"Convenio: {convenio_nombre}", estilos["Heading2"]
            ),
            Paragraph(
                f"Fecha de corte: {fecha_corte.isoformat()}",
                estilos["Normal"],
            ),
            Paragraph(
                "Documento emitido por FinancIA. El total es la suma exacta "
                "de las líneas y excluye Gastos Anulados.",
                estilos["Italic"],
            ),
            Spacer(1, 6 * mm),
        ]

        datos_lineas = [
            ["Fecha Soporte", "Proveedor", "NIT", "Rubro", "Valor"]
        ]
        for linea in lineas:
            datos_lineas.append(
                [
                    linea.fecha_soporte.isoformat(),
                    linea.proveedor_nombre,
                    linea.proveedor_nit.valor,
                    str(linea.rubro_id),
                    str(linea.valor),
                ]
            )
        datos_lineas.append(["", "", "", "TOTAL", str(total)])
        tabla_lineas = Table(
            datos_lineas, colWidths=[25 * mm, 55 * mm, 28 * mm, 40 * mm, 28 * mm]
        )
        tabla_lineas.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EEF7")),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ]
            )
        )
        elementos.append(tabla_lineas)
        elementos.append(Spacer(1, 8 * mm))

        elementos.append(
            Paragraph("Saldos por Rubro a la Fecha de corte", estilos["Heading2"])
        )
        datos_saldos = [["Código", "Rubro", "Tope", "Ejecutado", "Saldo"]]
        for saldo in saldos:
            datos_saldos.append(
                [
                    saldo.codigo,
                    saldo.nombre,
                    str(saldo.tope),
                    str(saldo.ejecutado_hasta_corte),
                    str(saldo.saldo_disponible),
                ]
            )
        tabla_saldos = Table(
            datos_saldos, colWidths=[25 * mm, 60 * mm, 30 * mm, 30 * mm, 30 * mm]
        )
        tabla_saldos.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EEF7")),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ]
            )
        )
        elementos.append(tabla_saldos)
        elementos.append(Spacer(1, 8 * mm))
        elementos.append(
            Paragraph(
                "Documento generado automáticamente; las respuestas "
                "normativas del asistente son orientativas y no constituyen "
                "concepto jurídico (SUP-03).",
                estilos["Italic"],
            )
        )
        elementos.append(
            Paragraph(
                f"Informe ID: {informe_id} · Organización: {organizacion_id} "
                f"· Convenio: {convenio_id}",
                estilos["Normal"],
            )
        )
        documento.build(elementos)
        return buffer.getvalue()
