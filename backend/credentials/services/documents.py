from io import BytesIO
from textwrap import wrap

import qrcode
from django.conf import settings
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


PLUM = HexColor("#301024")
RICE = HexColor("#F5F2EB")
MUTED = HexColor("#795669")
ROSE = HexColor("#B4849C")
NOCTURNE = HexColor("#261824")
FOLIO = HexColor("#FAF4EC")
ARCHITECTURAL = HexColor("#F7F2ED")


def _draw_fitted(pdf, text, x, y, max_width, font_name, font_size, min_size=12):
    while font_size > min_size and pdfmetrics.stringWidth(text, font_name, font_size) > max_width:
        font_size -= 1
    pdf.setFont(font_name, font_size)
    pdf.drawString(x, y, text)


def _draw_polygon(pdf, points, color):
    path = pdf.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    path.close()
    pdf.setFillColor(color)
    pdf.drawPath(path, fill=1, stroke=0)


def _draw_brand_mark(pdf, x, y, scale, main_color, accent_color, cutout_color):
    """Draw the B4 three-record mark with native PDF vector paths."""
    for offset, color in ((0, main_color), (22, accent_color), (44, main_color)):
        transform = lambda point: (x + (point[0] + offset) * scale, y + (48 - point[1]) * scale)
        outer = [transform(point) for point in ((2, 13), (15, 5), (28, 11), (28, 35), (15, 43), (2, 36))]
        opening = [transform(point) for point in ((6, 14), (15, 9), (24, 13), (15, 18))]
        _draw_polygon(pdf, outer, color)
        _draw_polygon(pdf, opening, cutout_color)


def credential_pdf(credential, verification_base_url=None):
    output = BytesIO()
    width, height = landscape(A4)
    pdf = canvas.Canvas(output, pagesize=(width, height))
    template_key = getattr(credential.template, "key", "editorial")
    is_nocturne = template_key == "nocturne"
    is_folio = template_key == "folio"
    is_architectural = template_key == "architectural"
    ink = RICE if is_nocturne else PLUM
    secondary = ROSE if is_nocturne else MUTED
    pdf.setFillColor(NOCTURNE if is_nocturne else FOLIO if is_folio else ARCHITECTURAL if is_architectural else RICE)
    pdf.rect(0, 0, width, height, fill=1, stroke=0)
    if is_folio:
        pdf.setFillColor(PLUM)
        pdf.rect(0, 0, 9 * mm, height, fill=1, stroke=0)
        pdf.setFillColor(ROSE)
        pdf.rect(0, 0, 9 * mm, 70 * mm, fill=1, stroke=0)
        pdf.setStrokeColor(HexColor("#D9C9BD"))
        pdf.setLineWidth(0.4 * mm)
        pdf.rect(15 * mm, 10 * mm, width - 25 * mm, height - 20 * mm, fill=0, stroke=1)
    elif is_architectural:
        pdf.setFillColor(HexColor("#E8DCE4"))
        pdf.rect(width * 0.61, 0, width * 0.39, height, fill=1, stroke=0)
        pdf.setStrokeColor(HexColor("#C8AEBF"))
        pdf.setLineWidth(0.35 * mm)
        pdf.line(width * 0.61, 0, width * 0.61, height)
        for radius in (39, 55, 71):
            pdf.circle(width - 42 * mm, height / 2, radius * mm, fill=0, stroke=1)
    elif is_nocturne:
        pdf.setStrokeColor(ROSE)
        pdf.setLineWidth(0.35 * mm)
        pdf.rect(13 * mm, 12 * mm, width - 26 * mm, height - 24 * mm, fill=0, stroke=1)
        pdf.setFillColor(ROSE)
        pdf.rect(0, height - 8 * mm, width, 8 * mm, fill=1, stroke=0)
    else:
        pdf.setFillColor(PLUM)
        pdf.rect(0, height - 34 * mm, width, 34 * mm, fill=1, stroke=0)
    header_ink = PLUM if is_folio or is_architectural else RICE
    _draw_brand_mark(pdf, 24 * mm, height - 28 * mm, 0.25 * mm, header_ink, ROSE, FOLIO if is_folio else ARCHITECTURAL if is_architectural else NOCTURNE if is_nocturne else PLUM)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.setFillColor(header_ink)
    pdf.drawString(46 * mm, height - 21 * mm, "Wisdom")
    pdf.setFont("Helvetica", 8)
    pdf.drawRightString(width - 24 * mm, height - 20 * mm, "VERIFIABLE QUALIFICATION")

    if credential.institution.is_demo:
        pdf.setFillColor(secondary)
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawCentredString(width / 2, height - 44 * mm, "FICTIONAL DEMONSTRATION ISSUER - SAMPLE AWARD")

    pdf.setFillColor(ink)
    if is_architectural or is_folio:
        x = (28 if is_architectural else 34) * mm
        max_width = (145 if is_architectural else 205) * mm
        name_font = "Helvetica-Bold" if is_architectural else "Times-Bold"
        title_font = "Helvetica-Bold" if is_architectural else "Times-Bold"
        pdf.setFont("Helvetica", 11)
        pdf.drawString(x, height - 58 * mm, "THIS CREDENTIAL CERTIFIES THAT")
        _draw_fitted(pdf, credential.recipient_name, x, height - 76 * mm, max_width, name_font, 31)
        pdf.setStrokeColor(secondary)
        pdf.line(x, height - 81 * mm, x + max_width, height - 81 * mm)
        pdf.setFont("Helvetica", 12)
        pdf.drawString(x, height - 94 * mm, "has earned the qualification")
        _draw_fitted(pdf, credential.qualification_title, x, height - 109 * mm, max_width, title_font, 23)
        _draw_fitted(pdf, f"Issued by {credential.institution.name}", x, height - 121 * mm, max_width, "Helvetica", 11, 9)
    else:
        pdf.setFont("Helvetica", 11)
        pdf.drawCentredString(width / 2, height - 58 * mm, "THIS CREDENTIAL CERTIFIES THAT")
        pdf.setFont("Helvetica-Bold", 29)
        pdf.drawCentredString(width / 2, height - 75 * mm, credential.recipient_name)
        pdf.setStrokeColor(secondary)
        pdf.line(width / 2 - 70 * mm, height - 80 * mm, width / 2 + 70 * mm, height - 80 * mm)
        pdf.setFont("Helvetica", 12)
        pdf.drawCentredString(width / 2, height - 93 * mm, "has earned the qualification")
        pdf.setFont("Helvetica-Bold", 21)
        pdf.drawCentredString(width / 2, height - 108 * mm, credential.qualification_title)
        pdf.setFont("Helvetica", 11)
        pdf.drawCentredString(width / 2, height - 119 * mm, f"Issued by {credential.institution.name}")

    pdf.setFillColor(secondary)
    pdf.setFont("Helvetica-Bold", 7)
    pdf.drawString(24 * mm, 68 * mm, "COMPELLIO TAR REFERENCE AT ISSUANCE" if credential.registry_record.mode == "live" else "LOCAL DEMONSTRATION REFERENCE")
    pdf.setFillColor(ink)
    pdf.setFont("Courier-Bold", 8)
    for line_index, line in enumerate(wrap(credential.registry_record.tar_id, width=160, break_on_hyphens=False)):
        pdf.drawString(24 * mm, (62 - line_index * 4) * mm, line)
    if credential.institution.is_demo:
        pdf.setFont("Helvetica", 8)
        pdf.drawCentredString(width / 2, 47 * mm, "Registry evidence does not establish this fictional issuer's real-world identity or authority.")

    verification_base_url = verification_base_url or f"{settings.PUBLIC_APP_URL}/verify"
    verification_url = f"{verification_base_url}/{credential.identifier}"
    qr = qrcode.make(verification_url)
    qr_buffer = BytesIO()
    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    from reportlab.lib.utils import ImageReader
    pdf.drawImage(ImageReader(qr_buffer), width - 47 * mm, 18 * mm, 25 * mm, 25 * mm, mask="auto")
    pdf.setFont("Helvetica", 7)
    pdf.setFillColor(secondary)
    pdf.drawRightString(width - 24 * mm, 14 * mm, "Scan to verify")
    pdf.setFillColor(ink)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(24 * mm, 35 * mm, credential.authorized_signatory)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(24 * mm, 29 * mm, "Demonstration signatory" if credential.institution.is_demo else "Authorized signatory")
    pdf.drawCentredString(width / 2, 29 * mm, f"Issued {credential.issue_date:%d %B %Y}")
    pdf.drawCentredString(width / 2, 23 * mm, credential.identifier)
    pdf.save()
    output.seek(0)
    return output


def assessment_pdf(assessment):
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    width, height = A4
    pdf.setFillColor(PLUM)
    pdf.rect(0, height - 38 * mm, width, 38 * mm, fill=1, stroke=0)
    _draw_brand_mark(pdf, 20 * mm, height - 30 * mm, 0.25 * mm, RICE, ROSE, PLUM)
    pdf.setFillColor(RICE)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(42 * mm, height - 22 * mm, "Wisdom eligibility report")
    pdf.setFillColor(PLUM)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(20 * mm, height - 58 * mm, assessment.opportunity.title)
    pdf.setFont("Helvetica", 11)
    pdf.drawString(20 * mm, height - 68 * mm, f"Profile: {assessment.profile.name}")
    pdf.drawString(20 * mm, height - 76 * mm, f"Outcome: {assessment.status.replace('_', ' ').title()}")
    y = height - 94 * mm
    snapshot = assessment.snapshot
    for heading, items in [
        ("Satisfied mandatory requirements", snapshot.get("mandatory_satisfied", [])),
        ("Missing mandatory requirements", snapshot.get("mandatory_missing", [])),
        ("Qualification pathway", snapshot.get("pathway", [])),
    ]:
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(20 * mm, y, heading)
        y -= 7 * mm
        pdf.setFont("Helvetica", 10)
        for item in items or ["None"]:
            pdf.drawString(25 * mm, y, f"- {item}")
            y -= 6 * mm
        y -= 4 * mm
    pdf.setFillColor(secondary)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(20 * mm, 18 * mm, "This report evaluates configured demonstration requirements and is not an official licensing or employment decision.")
    pdf.save()
    output.seek(0)
    return output

