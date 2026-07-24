import io
import pdfplumber


def extract_text_from_pdf_bytes(data: bytes) -> str:
    text_chunks = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            text_chunks.append(t)
    return "\n".join(text_chunks).strip()


def extract_text_from_upload(filename: str, data: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf_bytes(data)
    # Treat everything else (.txt, .eml exported as text, etc.) as plain text
    return data.decode("utf-8", errors="ignore")
