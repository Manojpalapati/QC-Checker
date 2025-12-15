import fitz  # PyMuPDF
import numpy as np
from PIL import Image
import io

def convert_pdf_to_images(pdf_path, dpi=300):
    """
    Convert each page of a PDF to high-resolution images
    
    Args:
        pdf_path: Path to PDF file
        dpi: Resolution for rendering (default 300 for high quality)
    
    Returns:
        List of numpy arrays (images) for each page
    """
    images = []
    
    try:
        # Open PDF
        pdf_document = fitz.open(pdf_path)
        
        # Calculate zoom factor for desired DPI
        zoom = dpi / 72  # 72 is default DPI
        mat = fitz.Matrix(zoom, zoom)
        
        # Convert each page
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            
            # Render page to pixmap
            pix = page.get_pixmap(matrix=mat)
            
            # Convert to PIL Image then to numpy array
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            img_array = np.array(img)
            
            images.append(img_array)
        
        pdf_document.close()
        return images
    
    except Exception as e:
        raise Exception(f"Error converting PDF to images: {str(e)}")

def get_pdf_page_count(pdf_path):
    """Get the number of pages in a PDF"""
    try:
        pdf_document = fitz.open(pdf_path)
        count = len(pdf_document)
        pdf_document.close()
        return count
    except Exception as e:
        raise Exception(f"Error reading PDF: {str(e)}")