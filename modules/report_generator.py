from collections import Counter
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def pdf_report(audit, synthetic=False):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, leftMargin=46, rightMargin=46, topMargin=50, bottomMargin=46,
                            title="SEOAudit AI | Website audit", author="SEOAudit AI")
    styles = getSampleStyleSheet()
    # ReportLab ships Vera. Windows Nirmala UI covers common Indic text.
    font_path = Path("C:/Windows/Fonts/Nirmala.ttf")
    font = "Helvetica"
    if font_path.is_file():
        try:
            pdfmetrics.registerFont(TTFont("Audit Unicode", str(font_path)))
            font = "Audit Unicode"
        except (OSError, ValueError):
            pass
    for style in ("Normal", "Heading1", "Heading2"):
        styles[style].fontName = font
        styles[style].textColor = colors.HexColor("#112D2B")
    styles["Normal"].leading = 15
    styles.add(ParagraphStyle("Kicker", fontName="Helvetica-Bold", fontSize=10, leading=15,
                              textColor=colors.HexColor("#087F72"), alignment=TA_LEFT))
    flow = []

    def p(text, style="Normal"):
        return Paragraph(escape(str(text)), styles[style])

    def add(text, style="Normal"):
        flow.append(p(text, style))
        flow.append(Spacer(1, 5))

    def grid(headers, rows, widths):
        cells = [[p(value) for value in row] for row in [headers, *rows]]
        frame = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
        frame.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                   ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#BEE4D8")),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                                    [colors.HexColor("#F0F7F4"), colors.white]),
                                   ("TOPPADDING", (0, 0), (-1, -1), 6),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        flow.extend([frame, Spacer(1, 9)])

    def section(title):
        add(title, "Heading2")

    c = audit.crawl
    counts = Counter(f["Severity"] for f in audit.findings)
    add("SEOAUDIT AI  /  WEBSITE REPORT", "Kicker")
    add("Synthetic demo audit" if synthetic else "Website SEO audit", "Heading1")
    add(c.seed)
    add(f"Audit date (UTC)  {audit.date}")
    add(f"Scope  {len(c.pages)} HTML pages from {len(c.attempts)} crawl attempts. "
        f"Configured limit {c.max_pages} pages and depth {c.max_depth}.")
    section("Executive summary")
    add(f"SEO health  {audit.score if audit.score is not None else 'Unavailable'} / 100")
    add(f"{counts['Critical']} critical issues, {counts['Warning']} warnings, {counts['Passed']} passed checks, "
        f"and {counts['Unavailable']} unavailable results.")
    grid(["Category", "Score", "Applied weight"],
         [[row["Category"], row["Score"] if row["Score"] is not None else "Unavailable",
           f"{row['Applied weight']}%"] for row in audit.categories], [235, 90, 120])
    section("Critical issues")
    critical = [row for row in audit.findings if row["Severity"] == "Critical"]
    if critical:
        grid(["Check and page", "Action"], [[f"{row['Check']} | {row['URL'][:220]}",
             f"{row['Evidence'][:180]}. {row['Recommendation']}"] for row in critical], [220, 267])
    else:
        add("No critical issues in the available checks.")
    section("Keyword and content opportunities")
    add(f"Target phrase  {audit.keyword or 'Unspecified'}")
    add("Top observed phrases  " + (", ".join(row["Phrase"] for row in audit.keywords[:12]) or "Unavailable"))
    for row in [f for f in audit.findings if f["Category"] == "Content optimization" and f["Severity"] == "Warning"][:8]:
        add(f"{row['URL'][:160]} | {row['Recommendation']}")
    for row in audit.recommendations[:5]:
        add(f"Internal link candidate  {row['Source URL'][:140]} to {row['Destination URL'][:140]} "
            f"({row['Similarity']:.2f}). Anchor: {row['Suggested anchor']}.")
    section("Performance findings")
    if not audit.performance:
        add("PageSpeed data unavailable. Run PageSpeed from the dashboard to include results.")
    for mode, result in audit.performance.items():
        add(f"{mode.title()} Lighthouse score  {result['score'] if result['score'] is not None else 'Unavailable'}")
        if result.get("error"):
            add(result["error"])
        if result.get("metrics"):
            keys = ("Lighthouse lab", "Page field p75", "Origin field p75")
            grid(["Metric", "Lab", "Page field p75", "Origin field p75"],
                 [[f"{row['Metric']} {row['Unit']}".strip(), *[
                     round(row[k], 2) if row[k] is not None else "Unavailable" for k in keys]]
                  for row in result["metrics"]], [102, 110, 135, 140])
        for finding in result.get("opportunities", [])[:5]:
            add(finding["Finding"])
    section("Prioritized recommendations")
    priority = sorted([row for row in audit.findings if row["Severity"] in ("Critical", "Warning")],
                      key=lambda row: row["Severity"] != "Critical")
    seen = set()
    for row in priority:
        action = row["Recommendation"]
        if action and action not in seen and len(seen) < 16:
            seen.add(action)
            add(f"{row['Severity']} | {row['Check']} | {action}")
    if not seen:
        add("No recommendations for the available checks.")
    section("Data limitations")
    add("The scores are custom heuristics. A bounded crawl observes static HTML, sampled destinations and accessible "
        "sitemaps. Check rendered content and indexing separately. Keyword frequency does not represent search demand. "
        "The readiness score does not measure AI citations. Field data appears only when provided by CrUX.")

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#BEE4D8"))
        canvas.line(46, 0.49 * inch, document.pagesize[0] - 46, 0.49 * inch)
        canvas.setFillColor(colors.HexColor("#40635C"))
        canvas.setFont("Helvetica", 8)
        canvas.drawString(46, 22, "SEOAudit AI  |  Website report")
        canvas.drawRightString(document.pagesize[0] - 46, 22, str(document.page))
        canvas.restoreState()

    doc.build(flow, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
