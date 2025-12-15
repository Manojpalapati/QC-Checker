import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import numpy as np
import io

def extract_text_from_pdf(pdf_path, use_ocr=False):
    """
    Extract text from PDF using native text or OCR
    
    Args:
        pdf_path: Path to PDF file
        use_ocr: Force OCR even if native text exists
    
    Returns:
        List of dicts with page number and text content
    """
    text_data = []
    
    try:
        pdf_document = fitz.open(pdf_path)
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            text = ""
            
            if use_ocr:
                # Use OCR
                text = extract_text_with_ocr(page)
            else:
                # Try native text extraction first
                text = page.get_text()
                
                # If no text found, use OCR
                if not text.strip():
                    text = extract_text_with_ocr(page)
            
            text_data.append({
                'page': page_num + 1,
                'text': text,
                'word_count': len(text.split())
            })
        
        pdf_document.close()
        return text_data
    
    except Exception as e:
        raise Exception(f"Error extracting text: {str(e)}")

def extract_text_with_ocr(page, dpi=300):
    """
    Extract text from a PDF page using OCR
    
    Args:
        page: PyMuPDF page object
        dpi: Resolution for rendering
    
    Returns:
        Extracted text string
    """
    try:
        # Render page to image
        zoom = dpi / 72
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        
        # Convert to PIL Image
        img_data = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_data))
        
        # Perform OCR
        text = pytesseract.image_to_string(img)
        
        return text
    
    except Exception as e:
        return ""

def extract_text_with_positions(pdf_path):
    """
    Extract text with bounding box positions for layout analysis
    
    Returns:
        List of dicts with text blocks and their positions
    """
    text_blocks = []
    
    try:
        pdf_document = fitz.open(pdf_path)
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            text_blocks.append({
                                'page': page_num + 1,
                                'text': span['text'],
                                'bbox': span['bbox'],  # (x0, y0, x1, y1)
                                'font': span['font'],
                                'size': span['size']
                            })
        
        pdf_document.close()
        return text_blocks
    
    except Exception as e:
        raise Exception(f"Error extracting text positions: {str(e)}")