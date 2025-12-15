import fitz  # PyMuPDF
from collections import Counter

def extract_fonts(pdf_path):
    """
    Extract all fonts used in a PDF
    
    Args:
        pdf_path: Path to PDF file
    
    Returns:
        List of font information
    """
    fonts = []
    
    try:
        pdf_document = fitz.open(pdf_path)
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            fonts.append({
                                'page': page_num + 1,
                                'font': span['font'],
                                'size': round(span['size'], 2),
                                'color': span.get('color', 0),
                                'flags': span.get('flags', 0)  # bold, italic, etc.
                            })
        
        pdf_document.close()
        return fonts
    
    except Exception as e:
        raise Exception(f"Error extracting fonts: {str(e)}")

def compare_fonts(pdf_path1, pdf_path2):
    """
    Compare fonts between two PDFs
    
    Returns:
        Dictionary with font comparison results
    """
    fonts1 = extract_fonts(pdf_path1)
    fonts2 = extract_fonts(pdf_path2)
    
    # Get unique font families
    font_families1 = set(f['font'] for f in fonts1)
    font_families2 = set(f['font'] for f in fonts2)
    
    # Get font sizes
    font_sizes1 = Counter(f['size'] for f in fonts1)
    font_sizes2 = Counter(f['size'] for f in fonts2)
    
    # Find differences
    only_in_original = font_families1 - font_families2
    only_in_comparison = font_families2 - font_families1
    common_fonts = font_families1 & font_families2
    
    return {
        'fonts_match': font_families1 == font_families2,
        'original_fonts': list(font_families1),
        'comparison_fonts': list(font_families2),
        'common_fonts': list(common_fonts),
        'only_in_original': list(only_in_original),
        'only_in_comparison': list(only_in_comparison),
        'font_sizes_original': dict(font_sizes1),
        'font_sizes_comparison': dict(font_sizes2),
        'total_fonts_original': len(fonts1),
        'total_fonts_comparison': len(fonts2)
    }