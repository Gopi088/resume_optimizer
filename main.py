import ollama
import os
import sys
import re

from utils import extract_text_from_pdf
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


# -------- PATH --------
def normalize_path(path):
    path = path.strip().strip('"')
    if path.startswith("C:\\"):
        path = path.replace("C:\\", "/mnt/c/")
        path = path.replace("\\", "/")
    return path


# -------- CLEAN TEXT --------
def clean_text(text):
    return text.replace("■", "").replace("", "").replace("●", "")


# -------- NORMALIZE (FOR DUPLICATE CHECK) --------
def normalize_line(line):
    line = line.lower()
    line = re.sub(r"\s+", " ", line)
    line = re.sub(r"[^\w\s@]", "", line)
    return line.strip()


# -------- HEADER --------
def extract_header(text):
    lines = text.split("\n")[:10]

    header = []
    seen = set()

    for line in lines:
        line = clean_text(line.strip())
        line = re.sub(r"\s+@", "@", line)

        if not line:
            continue

        norm = normalize_line(line)

        if norm not in seen:
            seen.add(norm)
            header.append(line)

    return header[:4]


# -------- CERTIFICATIONS --------
def extract_certifications(text):
    certs = []

    if "togaf" in text.lower():
        certs.append("TOGAF Certified")

    if "azure" in text.lower():
        certs.append("Azure Solution Architect")

    if "scrum" in text.lower() or "csm" in text.lower():
        certs.append("Certified Scrum Master")

    return list(dict.fromkeys(certs))[:3]


# -------- DETECTORS --------
def is_bullet(line):
    return line.startswith(("•", "-", "o", "", "■"))


def is_section(line):
    return line.isupper() and len(line.split()) <= 5


# -------- LLM --------
def improve_line(line, jd):
    prompt = f"""
Improve this resume bullet professionally.

STRICT:
- Do NOT add new info
- Do NOT explain
- Do NOT hallucinate
- Only rewrite cleanly

LINE:
{line}

JOB DESCRIPTION:
{jd[:500]}
"""

    response = ollama.chat(
        model="mistral",
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.2}
    )

    text = response["message"]["content"].strip()

    # REMOVE LLM GARBAGE
    if "this revised" in text.lower():
        return ""

    return text.replace('"', '')


# -------- MAIN --------
def save_to_pdf(header, certs, resume_text, jd, file_name):
    doc = SimpleDocTemplate(file_name)
    styles = getSampleStyleSheet()

    # STYLES
    name_style = ParagraphStyle('name', parent=styles['Heading1'], alignment=1)
    role_style = ParagraphStyle('role', parent=styles['Normal'], alignment=1, textColor=colors.grey)

    default_heading = ParagraphStyle('heading', parent=styles['Heading2'], textColor=colors.darkblue)
    edu_style = ParagraphStyle('edu', parent=styles['Heading2'], textColor=colors.green)
    skill_style = ParagraphStyle('skill', parent=styles['Heading2'], textColor=colors.purple)

    cert_style = ParagraphStyle(
        'cert',
        parent=styles['Normal'],
        alignment=1,
        textColor=colors.white,
        backColor=colors.HexColor("#0D47A1"),
        borderPadding=8,
        spaceAfter=6
    )

    story = []

    # HEADER
    if header:
        story.append(Paragraph(header[0], name_style))
    if len(header) > 1:
        story.append(Paragraph(header[1], role_style))

    for line in header[2:]:
        story.append(Paragraph(line, styles["Normal"]))

    story.append(Spacer(1, 10))

    # CERTIFICATIONS
    if certs:
        story.append(Paragraph("<b>Certifications</b>", default_heading))
        for c in certs:
            story.append(Paragraph(c, cert_style))
        story.append(Spacer(1, 10))

    # BODY
    seen_lines = set()
    current_section = ""

    for raw_line in resume_text.split("\n"):
        line = clean_text(raw_line.strip())

        if not line:
            continue

        norm = normalize_line(line)

        if norm in seen_lines:
            continue
        seen_lines.add(norm)

        if line in header:
            continue

        # SECTION
        if is_section(line):
            current_section = line

            if "EDUCATION" in line:
                style = edu_style
            elif "SKILL" in line:
                style = skill_style
            else:
                style = default_heading

            story.append(Spacer(1, 10))
            story.append(Paragraph(f"<b>{line}</b>", style))
            continue

        # BULLET
        if is_bullet(line):
            improved = improve_line(line, jd)

            if not improved:
                continue

            story.append(Paragraph(f"• {improved}", styles["Normal"]))
        else:
            story.append(Paragraph(line, styles["Normal"]))

    doc.build(story)


# -------- EXECUTION --------
resume_path = normalize_path(input("Enter resume path: "))

print("1. Paste JD\n2. Load JD")
choice = input("Choice: ")

if choice == "1":
    jd = sys.stdin.read()
else:
    jd_path = normalize_path(input("Enter JD path: "))
    from docx import Document
    jd = "\n".join([p.text for p in Document(jd_path).paragraphs])

resume_text = extract_text_from_pdf(resume_path)
resume_text = clean_text(resume_text)

header = extract_header(resume_text)
certs = extract_certifications(resume_text)

base = os.path.splitext(os.path.basename(resume_path))[0]
output = f"{base}_updated.pdf"

save_to_pdf(header, certs, resume_text, jd, output)

print(f"\n✅ FINAL UNIVERSAL RESUME: {output}")