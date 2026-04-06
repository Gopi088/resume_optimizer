import os
import PyPDF2

def extract_text_from_pdf(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"{file_path} not found")

    if os.path.getsize(file_path) == 0:
        raise ValueError("PDF file is empty. Please provide a valid resume.")

    text = ""
    with open(file_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page in reader.pages:
            text += page.extract_text() + "\n"

    return text