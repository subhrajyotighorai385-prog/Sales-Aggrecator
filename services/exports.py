"""Report exports: CSV, styled Excel workbook and a ReportLab PDF.

All amounts are rendered in INR.  Every exporter receives the already-filtered
transaction list plus the threshold so premium rows stay consistent with the
dashboard, analytics page and report preview.
"""
import csv
import io
from datetime import datetime

from services import sales_processor as sp


def inr(value, decimals=2):
    """Indian digit grouping, e.g. 8,53,671.00."""
    number = float(value or 0)
    fixed = f"{abs(number):,.{decimals}f}"
    whole, dot, fraction = fixed.partition(".")
    whole = whole.replace(",", "")
    if len(whole) > 3:
        tail = whole[-3:]
        head = whole[:-3]
        groups = []
        while head:
            groups.insert(0, head[-2:])
            head = head[:-2]
        whole = ",".join(groups + [tail])
    return f"₹{whole}" + (dot + fraction if dot else "")


def _csv_bytes(rows, premium_only=False, threshold=5000):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "transaction_ref", "product_name", "company_name",
            "transaction_date", "category", "payment_status", "sales_amount",
        ]
    )
    source = rows
    if premium_only:
        source, _ = sp.split_by_threshold(rows, threshold)
        source = sorted(
            source, key=lambda t: t["transaction_date"], reverse=True
        )
    for row in source:
        writer.writerow(
            [
                row["transaction_ref"],
                row["product_name"],
                row["company_name"],
                str(row["transaction_date"])[:10],
                row.get("category") or "",
                row.get("payment_status") or "",
                f"{float(row['sales_amount']):.2f}",
            ]
        )
    return buffer.getvalue().encode("utf-8-sig")


def transactions_csv(rows):
    return _csv_bytes(rows)


def premium_csv(rows, threshold):
    return _csv_bytes(rows, premium_only=True, threshold=threshold)


def excel_report(rows, threshold):
    """Two-sheet workbook: styled transactions plus a KPI summary sheet."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    summary = sp.summarize(rows, threshold)
    premium, _ = sp.split_by_threshold(rows, threshold)

    header_fill = PatternFill("solid", fgColor="0F172A")
    header_font = Font(color="22D3EE", bold=True)
    title_font = Font(size=14, bold=True, color="0F172A")

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "Transactions"
    sheet.append(
        [
            "Reference", "Product", "Company", "Date",
            "Category", "Status", "Amount (INR)", "Tier",
        ]
    )
    premium_ids = {id(item) for item in premium}
    for cell in sheet[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
    for row in sorted(rows, key=lambda t: str(t["transaction_date"]), reverse=True):
        tier = "Premium" if id(row) in premium_ids else "Normal"
        sheet.append(
            [
                row["transaction_ref"],
                row["product_name"],
                row["company_name"],
                str(row["transaction_date"])[:10],
                row.get("category") or "",
                row.get("payment_status") or "",
                float(row["sales_amount"]),
                tier,
            ]
        )
    for column in ("A", "B", "C", "D", "E", "F", "G", "H"):
        sheet.column_dimensions[column].width = 20

    kpis = workbook.create_sheet("KPI Summary")
    kpis.append(["High-Value Sales Aggregator — Report Summary"])
    kpis["A1"].font = title_font
    kpis.append([])
    kpis.append(["Generated", datetime.now().strftime("%Y-%m-%d %H:%M")])
    kpis.append(["Premium threshold", f"₹{threshold:,.2f}"])
    kpis.append(["Total sales", inr(summary["total_sales"])])
    kpis.append(["Transactions", summary["count"]])
    kpis.append(["Premium transactions", summary["premium_count"]])
    kpis.append(["Premium revenue", inr(summary["premium_revenue"])])
    kpis.append(["Normal revenue", inr(summary["normal_revenue"])])
    kpis.append(["Average sale", inr(summary["average"])])
    kpis.append(["Highest sale", inr(summary["highest"])])
    kpis.append(["Lowest sale", inr(summary["lowest"])])
    kpis.append(["Premium percentage", f"{summary['premium_percent']:.1f}%"])
    kpis.column_dimensions["A"].width = 26
    kpis.column_dimensions["B"].width = 26

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def pdf_report(rows, threshold):
    """ReportLab PDF with summary cards and a premium transaction table."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    summary = sp.summarize(rows, threshold)
    premium, _ = sp.split_by_threshold(rows, threshold)
    premium = sorted(premium, key=lambda t: float(t["sales_amount"]), reverse=True)

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm,
        title="High-Value Sales Aggregator Report",
    )
    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "Heading", parent=styles["Title"], fontSize=18,
        textColor=colors.HexColor("#0F172A"), alignment=0,
    )
    label = ParagraphStyle(
        "Label", parent=styles["Normal"], fontSize=9,
        textColor=colors.HexColor("#475569"),
    )
    value = ParagraphStyle(
        "Value", parent=styles["Normal"], fontSize=13,
        textColor=colors.HexColor("#0F172A"), fontName="Helvetica-Bold",
    )

    story = [
        Paragraph("High-Value Sales Aggregator", heading),
        Paragraph(
            f"Generated {datetime.now().strftime('%d %b %Y, %H:%M')} · "
            f"premium threshold ₹{threshold:,.2f}",
            label,
        ),
        Spacer(1, 6 * mm),
    ]

    cards = [
        ("Total sales", inr(summary["total_sales"])),
        ("Transactions", str(summary["count"])),
        ("Premium count", str(summary["premium_count"])),
        ("Premium revenue", inr(summary["premium_revenue"])),
        ("Normal revenue", inr(summary["normal_revenue"])),
        ("Premium share", f"{summary['premium_percent']:.1f}%"),
        ("Average sale", inr(summary["average"])),
        ("Highest / lowest", f"{inr(summary['highest'])} / {inr(summary['lowest'])}"),
    ]
    card_data = [
        [Paragraph(lbl, label) for lbl, _ in cards],
        [Paragraph(val, value) for _, val in cards],
    ]
    card_table = Table(card_data, colWidths=[45 * mm] * 4)
    card_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story += [card_table, Spacer(1, 6 * mm)]

    story.append(
        Paragraph(
            f"Premium transactions above threshold ({len(premium)} records)",
            styles["Heading2"],
        )
    )
    table_data = [["Reference", "Company", "Product", "Date", "Amount"]]
    for row in premium:
        table_data.append(
            [
                row["transaction_ref"],
                row["company_name"],
                row["product_name"],
                str(row["transaction_date"])[:10],
                inr(row["sales_amount"]),
            ]
        )
    if len(table_data) == 1:
        table_data.append(["—", "No premium transactions", "", "", ""])

    premium_table = Table(table_data, colWidths=[26 * mm, 34 * mm, 52 * mm, 26 * mm, 30 * mm])
    premium_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#F1F5F9")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(premium_table)
    document.build(story)
    return buffer.getvalue()
