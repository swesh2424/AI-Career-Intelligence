from pathlib import Path
from pypdf import PdfReader
from docx import Document

def extract_resume_text(file_path):
    file_extension = Path(file_path).suffix.lower()


    if file_extension == ".pdf":
        try:
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
            return text
        except Exception as e:
            raise ValueError(f"Error reading PDF file: {e}")

    elif file_extension == ".docx":
        try:
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text
        except Exception as e:
            raise ValueError(f"Error reading DOCX file: {e}")

    else:
        raise ValueError("Unsupported file format. Please upload a PDF or DOCX file.")
    