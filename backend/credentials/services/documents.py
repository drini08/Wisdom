from io import BytesIO

import qrcode
from django.conf import settings
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


PLUM = HexColor("#301024")
RICE = HexColor("#F5F2EB")
MUTED = HexColor("#795669")


def credential_pdf(credential, verification_base_url=None):
    output = BytesIO()
    width, height = landscape(A4)
    pdf = canvas.Canvas(output, pagesize=(width, height))
    pdf.setFillColor(RICE)
    pdf.rect(0, 0, width, height, fill=1, stroke=0)
    pdf.setFillColor(PLUM)
    pdf.rect(0, height - 34 * mm, width, 34 * mm, fill=1, stroke=0)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.setFillColor(RICE)
    pdf.drawString(24 * mm, height - 21 * mm, "WISDOM")
    pdf.setFont("Helvetica", 8)
    pdf.drawRightString(width - 24 * mm, height - 20 * mm, "VERIFIABLE QUALIFICATION")

    pdf.setFillColor(PLUM)
    pdf.setFont("Helvetica", 11)
    pdf.drawCentredString(width / 2, height - 58 * mm, "THIS CREDENTIAL CERTIFIES THAT")
    pdf.setFont("Helvetica-Bold", 29)
    pdf.drawCentredString(width / 2, height - 75 * mm, credential.recipient_name)
    pdf.setStrokeColor(MUTED)
    pdf.line(width / 2 - 70 * mm, height - 80 * mm, width / 2 + 70 * mm, height - 80 * mm)
    pdf.setFont("Helvetica", 12)
    pdf.drawCentredString(width / 2, height - 93 * mm, "has earned the qualification")
    pdf.setFont("Helvetica-Bold", 21)
    pdf.drawCentredString(width / 2, height - 108 * mm, credential.qualification_title)
    pdf.setFont("Helvetica", 11)
    pdf.drawCentredString(width / 2, height - 119 * mm, f"Issued by {credential.institution.name}")

    verification_base_url = verification_base_url or f"{settings.PUBLIC_APP_URL}/verify"
    verification_url = f"{verification_base_url}/{credential.identifier}"
    qr = qrcode.make(verification_url)
    qr_buffer = BytesIO()
    qr.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    from reportlab.lib.utils import ImageReader
    pdf.drawImage(ImageReader(qr_buffer), width - 47 * mm, 18 * mm, 25 * mm, 25 * mm, mask="auto")
    pdf.setFont("Helvetica", 7)
    pdf.setFillColor(MUTED)
    pdf.drawRightString(width - 24 * mm, 14 * mm, "Scan to verify")
    pdf.setFillColor(PLUM)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(24 * mm, 35 * mm, credential.authorized_signatory)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(24 * mm, 29 * mm, "Authorized signatory")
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
    pdf.setFillColor(RICE)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(20 * mm, height - 22 * mm, "WISDOM ELIGIBILITY REPORT")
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
    pdf.setFillColor(MUTED)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(20 * mm, 18 * mm, "This report evaluates configured demonstration requirements and is not an official licensing or employment decision.")
    pdf.save()
    output.seek(0)
    return output

