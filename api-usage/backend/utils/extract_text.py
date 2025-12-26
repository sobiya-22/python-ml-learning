import pymupdf  # PyMuPDF
from typing import Union

def extract_text_from_pdf(pdf_bytes: Union[bytes, str]) -> str:
    """
    Extract text from a PDF given as bytes or file path.

    Args:
        pdf_bytes (bytes or str): PDF file content in bytes or file path.

    Returns:
        str: Extracted text from the PDF.
    """
    text = ""

    # If input is bytes
    if isinstance(pdf_bytes, bytes):
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    else:
        doc = pymupdf.open(pdf_bytes)

    for page in doc:
        text += page.get_text()

    doc.close()
    return text
