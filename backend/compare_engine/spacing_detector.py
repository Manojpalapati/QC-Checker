import fitz  # PyMuPDF
import numpy as np

def extract_spacing(pdf_path):
    """
    Extract spacing information from PDF
    
    Returns:
        Spacing metrics for the document
    """
    line_spacings = []
    
    try:
        pdf_document = fitz.open(pdf_path)
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            prev_y1 = None
            
            for block in blocks:
                if "lines" in block:
                    for line in block["lines"]:
                        bbox = line['bbox']
                        
                        if prev_y1 is not None:
                            # Calculate spacing between lines
                            spacing = bbox[1] - prev_y1
                            if spacing > 0:  # Only positive spacings
                                line_spacings.append({
                                    'page': page_num + 1,
                                    'spacing': round(spacing, 2)
                                })
                        
                        prev_y1 = bbox[3]
        
        pdf_document.close()
        return line_spacings
    
    except Exception as e:
        raise Exception(f"Error extracting spacing: {str(e)}")

def compare_spacing(pdf_path1, pdf_path2, tolerance=1.0):
    """
    Compare spacing between two PDFs
    
    Args:
        pdf_path1: Path to first PDF
        pdf_path2: Path to second PDF
        tolerance: Acceptable spacing difference in pixels
    
    Returns:
        Spacing comparison results
    """
    spacing1 = extract_spacing(pdf_path1)
    spacing2 = extract_spacing(pdf_path2)
    
    # Calculate average spacing
    avg_spacing1 = np.mean([s['spacing'] for s in spacing1]) if spacing1 else 0
    avg_spacing2 = np.mean([s['spacing'] for s in spacing2]) if spacing2 else 0
    
    # Find spacing differences
    spacing_diffs = []
    max_comparisons = min(len(spacing1), len(spacing2))
    
    for i in range(max_comparisons):
        diff = abs(spacing1[i]['spacing'] - spacing2[i]['spacing'])
        
        if diff > tolerance:
            spacing_diffs.append({
                'index': i,
                'page': spacing1[i]['page'],
                'original_spacing': spacing1[i]['spacing'],
                'comparison_spacing': spacing2[i]['spacing'],
                'difference': round(diff, 2)
            })
    
    consistency_score = 100 - (len(spacing_diffs) / max_comparisons * 100) if max_comparisons > 0 else 100
    
    return {
        'consistency_score': round(consistency_score, 2),
        'average_spacing_original': round(avg_spacing1, 2),
        'average_spacing_comparison': round(avg_spacing2, 2),
        'spacing_difference': round(abs(avg_spacing1 - avg_spacing2), 2),
        'total_comparisons': max_comparisons,
        'inconsistent_spacings': len(spacing_diffs),
        'spacing_violations': spacing_diffs[:10],  # Limit to first 10
        'tolerance_used': tolerance
    }