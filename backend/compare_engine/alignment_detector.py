import fitz  # PyMuPDF
import numpy as np

def extract_element_positions(pdf_path):
    """
    Extract positions of text elements for alignment analysis
    
    Returns:
        List of element positions
    """
    positions = []
    
    try:
        pdf_document = fitz.open(pdf_path)
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if "lines" in block:
                    bbox = block['bbox']  # (x0, y0, x1, y1)
                    positions.append({
                        'page': page_num + 1,
                        'x0': round(bbox[0], 2),
                        'y0': round(bbox[1], 2),
                        'x1': round(bbox[2], 2),
                        'y1': round(bbox[3], 2),
                        'width': round(bbox[2] - bbox[0], 2),
                        'height': round(bbox[3] - bbox[1], 2)
                    })
        
        pdf_document.close()
        return positions
    
    except Exception as e:
        raise Exception(f"Error extracting positions: {str(e)}")

def compare_alignment(pdf_path1, pdf_path2, tolerance=2.0):
    """
    Compare alignment of elements between two PDFs
    
    Args:
        pdf_path1: Path to first PDF
        pdf_path2: Path to second PDF
        tolerance: Acceptable pixel difference for alignment (default 2.0)
    
    Returns:
        Alignment comparison results
    """
    positions1 = extract_element_positions(pdf_path1)
    positions2 = extract_element_positions(pdf_path2)
    
    misalignments = []
    
    # Compare elements on same pages
    max_elements = min(len(positions1), len(positions2))
    
    for i in range(max_elements):
        pos1 = positions1[i]
        pos2 = positions2[i]
        
        # Calculate position differences
        x_diff = abs(pos1['x0'] - pos2['x0'])
        y_diff = abs(pos1['y0'] - pos2['y0'])
        
        if x_diff > tolerance or y_diff > tolerance:
            misalignments.append({
                'element_index': i,
                'page': pos1['page'],
                'x_offset': round(x_diff, 2),
                'y_offset': round(y_diff, 2),
                'original_position': (pos1['x0'], pos1['y0']),
                'comparison_position': (pos2['x0'], pos2['y0'])
            })
    
    alignment_score = 100 - (len(misalignments) / max_elements * 100) if max_elements > 0 else 100
    
    return {
        'alignment_score': round(alignment_score, 2),
        'total_elements_compared': max_elements,
        'misaligned_elements': len(misalignments),
        'misalignments': misalignments[:10],  # Limit to first 10
        'tolerance_used': tolerance
    }