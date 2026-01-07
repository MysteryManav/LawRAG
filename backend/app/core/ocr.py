import io
import pytesseract
import pdfplumber
from PIL import Image
import logging
import shutil
import os
try:
    import docx
except ImportError:
    docx = None

import pypdf

logger = logging.getLogger(__name__)

# Tesseract Setup
TESSERACT_CMD = shutil.which("tesseract")
if not TESSERACT_CMD:
    possible_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Tesseract-OCR\tesseract.exe")
    ]
    for p in possible_paths:
        if os.path.exists(p):
            TESSERACT_CMD = p
            break

if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
else:
    logger.warning("Tesseract Not Found! Image OCR will fail.")

def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, bool]:
    """Returns (text, was_ocr_used)"""
    text = ""
    # Method 1: pypdf (Fast)
    try:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            t = page.extract_text()
            if t: text += t + "\n"
        if text.strip(): return text, False
    except Exception as e:
        logger.warning(f"pypdf extraction failed: {e}")

    # Method 2: pdfplumber (Layout)
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t: text += t + "\n"
        if text.strip(): return text, False
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}")

    # Method 3: OCR (Fallback) - Requires pdf2image usually, skipping for now as simple fallback
    logger.info("No text found in PDF. OCR would be needed.")
    return "", False

def extract_text_from_image(file_bytes: bytes) -> tuple[str, bool]:
    try:
        image = Image.open(io.BytesIO(file_bytes))
        text = pytesseract.image_to_string(image)
        return text.strip(), True
    except Exception as e:
        logger.error(f"Image Extraction Error: {e}")
        raise e

def extract_text_from_docx(file_bytes: bytes) -> tuple[str, bool]:
    if not docx:
        return "Error: python-docx not installed.", False
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        text = "\n".join([para.text for para in doc.paragraphs])
        return text, False
    except Exception as e:
        logger.error(f"DOCX Extraction Error: {e}")
        return "", False

def extract_text(file_bytes: bytes, filename: str) -> tuple[str, bool]:
    fn = filename.lower()
    try:
        if fn.endswith('.pdf'):
            return extract_text_from_pdf(file_bytes)
        elif fn.endswith(('.png', '.jpg', '.jpeg')):
            return extract_text_from_image(file_bytes)
        elif fn.endswith('.docx'):
            return extract_text_from_docx(file_bytes)
        elif fn.endswith('.txt'):
            return file_bytes.decode('utf-8', errors='ignore'), False
    except Exception as e:
        logger.error(f"General Extraction Error for {filename}: {e}")
        raise e
    return "", False
