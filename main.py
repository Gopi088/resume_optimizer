import ollama
import os
import re

from utils import extract_text_from_pdf

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet


def extract_header_info(text):
    email = re.findall(r'\S+@\S+', text)
    phone = re.findall(r'\+?\d[\d\s-]{8,}', text)

    lines = text.split("\n")
    name = lines[0] if lines else ""

    return {
        "name": name.strip(),
        "email": email[0] if email else "",
        "phone": phone[0] if phone else ""
    }

def clean_text(text, header):
    lines = text.split("\n")
    cleaned = []
    seen_sections = set()

    for line in lines:
        line = line.strip()

        if not line:
            continue

        upper = line.upper()

        if upper in [
            "PROFILE", "CONTACT", "LOCATION",
            "CERTIFICATIONS", "LANGUAGES", "AWARDS"
        ]:
            if upper in seen_sections:
                continue
            seen_sections.add(upper)

        if line == header['name'] and line in cleaned:
            continue

        cleaned.append(line)

    return "\n".join(cleaned)


resume_path = input("Enter resume PDF path: ")

print("\n Paste Job Description (type END to finish):")

lines = []
while True:
    line = input()
    if line.strip().upper() == "END":
        break
    lines.append(line)

job_description = "\n".join(lines)

print("\n Starting...")

resume_text = extract_text_from_pdf(resume_path)

print("Resume extracted")
print("Resume length:", len(resume_text))
print("JD length:", len(job_description))


header = extract_header_info(resume_text)


prompt = f"""
You are a professional resume editor.

IMPORTANT:
You are NOT allowed to invent or change facts.

STRICT RULES:
- Do NOT add new job roles
- Do NOT change company names
- Do NOT change dates
- Do NOT create fake experience
- Do NOT remove projects
- Do NOT remove sections

ONLY DO THIS:
- Improve wording
- Add relevant keywords from job description
- Make bullet points stronger
- Align existing content with JD

VERY IMPORTANT:
- Keep EXACT same structure
- Keep ALL roles exactly
- Keep ALL projects exactly
- Only rewrite sentences for better impact

OUTPUT:
Return the FULL resume with improved wording only.
Do NOT include the job description.

JOB DESCRIPTION:
{job_description[:1500]}

RESUME:
{resume_text[:8000]}
"""

print("Sending to Mistral...")

response = ollama.chat(
    model="mistral",
    messages=[{"role": "user", "content": prompt}],
    options={
        "temperature": 0.3,
        "num_predict": 3000
    }
)

print("Got response")

rewritten_resume = response["message"]["content"]

cleaned_resume = clean_text(rewritten_resume, header)

def save_to_pdf(text, file_name):
    print("Saving PDF...")

    doc = SimpleDocTemplate(file_name)
    styles = getSampleStyleSheet()
    story = []

    for line in text.split("\n"):
        line = line.strip()

        if not line:
            story.append(Spacer(1, 10))

        elif line.upper() in [
            "PROFESSIONAL SUMMARY",
            "SKILLS",
            "EXPERIENCE",
            "RESPONSIBILITIES",
            "PROJECTS",
            "EDUCATION",
            "CERTIFICATIONS",
            "LANGUAGES",
            "AWARDS"
        ]:
            story.append(Spacer(1, 14))
            story.append(Paragraph(f"<b>{line}</b>", styles["Heading2"]))

        elif line.startswith("-"):
            story.append(Paragraph(f"• {line[1:]}", styles["Normal"]))

        else:
            story.append(Paragraph(line, styles["Normal"]))

    doc.build(story)



base_name = os.path.splitext(os.path.basename(resume_path))[0]
output_file = f"{base_name}_final_resume.pdf"

save_to_pdf(cleaned_resume, output_file)

print("\n Resume generated successfully!")
print(f" File saved as: {output_file}")