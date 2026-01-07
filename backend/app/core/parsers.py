# Multi-Format Document Parser with OCR Support
import logging
import io
import pypdf

logger = logging.getLogger(__name__)

def parse_document(file_content: bytes, filename: str) -> tuple[str, bool]:
    """
    Parses documents (PDF, DOCX, TXT) with OCR fallback for scanned PDFs.
    Returns (text, used_ocr).
    """
    fn = filename.lower()
    print(f"[PARSER] Starting parse for: {filename} ({len(file_content)} bytes)")
    
    try:
        if fn.endswith(".pdf"):
            return parse_pdf(file_content, filename)
        elif fn.endswith(".docx"):
            return parse_docx(file_content), False
        elif fn.endswith(".txt"):
            return file_content.decode('utf-8', errors='ignore'), False
        else:
            logger.warning(f"Unsupported file type: {filename}")
            return "", False
    except Exception as e:
        logger.error(f"Parse error for {filename}: {e}")
        return "", False

def parse_pdf(file_content: bytes, filename: str) -> tuple[str, bool]:
    """Parse PDF with OCR fallback."""
    text = ""
    used_ocr = False
    
    try:
        reader = pypdf.PdfReader(io.BytesIO(file_content))
        print(f"[PARSER] PDF has {len(reader.pages)} pages")
        
        for i, page in enumerate(reader.pages):
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        
        # If no text extracted, try OCR
        if not text.strip():
            print(f"[PARSER] No text found, attempting OCR...")
            text = ocr_pdf(file_content)
            used_ocr = bool(text.strip())
            
    except Exception as e:
        logger.error(f"PDF parse failed for {filename}: {e}")
        # Try OCR as fallback
        text = ocr_pdf(file_content)
        used_ocr = bool(text.strip())
    
    print(f"[PARSER] Total extracted: {len(text.strip())} chars, OCR={used_ocr}")
    return text, used_ocr

def parse_docx(file_content: bytes) -> str:
    """Parse DOCX file."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_content))
        text = "\n".join([para.text for para in doc.paragraphs])
        print(f"[PARSER] DOCX extracted: {len(text)} chars")
        return text
    except ImportError:
        logger.warning("python-docx not installed, DOCX support disabled")
        return ""
    except Exception as e:
        logger.error(f"DOCX parse failed: {e}")
        return ""

def ocr_pdf(file_content: bytes) -> str:
    """OCR a PDF using pdf2image and pytesseract."""
    try:
        from pdf2image import convert_from_bytes
        import pytesseract
        
        images = convert_from_bytes(file_content)
        text = ""
        for i, img in enumerate(images):
            page_text = pytesseract.image_to_string(img)
            text += page_text + "\n"
            print(f"[PARSER] OCR Page {i+1}: {len(page_text)} chars")
        
        return text
    except ImportError:
        logger.warning("OCR dependencies (pdf2image, pytesseract) not installed")
        return ""
    except Exception as e:
        logger.error(f"OCR failed: {e}")
        return ""
