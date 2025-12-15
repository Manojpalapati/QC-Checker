"""
Master PDF Layout Analyzer

Extracts golden reference layout metrics from Master Artwork PDF including:
- Text blocks with positions
- Character spacing (kerning)
- Line spacing (baseline distances)
- Font scaling ratios
- Field positioning and alignment
"""

import fitz  # PyMuPDF
import numpy as np
from typing import Dict, List, Tuple


def extract_master_layout(pdf_path: str) -> Dict:
    """
    Extract comprehensive layout information from Master PDF
    
    Args:
        pdf_path: Path to Master PDF
    
    Returns:
        Dictionary with layout metrics including text blocks, spacing, scaling
    """
    try:
        pdf_document = fitz.open(pdf_path)
        
        layout_data = {
            'page_count': len(pdf_document),
            'pages': [],
            'character_spacing': [],
            'line_spacing': [],
            'font_scaling': [],
            'field_positions': []
        }
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            page_data = extract_page_layout(page, page_num + 1)
            layout_data['pages'].append(page_data)
            
            # Aggregate metrics across pages
            layout_data['character_spacing'].extend(page_data['character_spacing'])
            layout_data['line_spacing'].extend(page_data['line_spacing'])
            layout_data['font_scaling'].extend(page_data['font_scaling'])
            layout_data['field_positions'].extend(page_data['field_positions'])
        
        # Calculate average/summary metrics
        layout_data['avg_char_spacing'] = calculate_average_spacing(layout_data['character_spacing'])
        layout_data['avg_line_spacing'] = calculate_average_spacing(layout_data['line_spacing'])
        layout_data['scaling_ratios'] = calculate_scaling_ratios(layout_data['font_scaling'])
        
        pdf_document.close()
        return layout_data
    
    except Exception as e:
        raise Exception(f"Error extracting master layout: {str(e)}")


def extract_page_layout(page, page_num: int) -> Dict:
    """
    Extract layout information from a single page
    
    Args:
        page: PyMuPDF page object
        page_num: Page number (1-indexed)
    
    Returns:
        Page layout data
    """
    blocks = page.get_text("dict")["blocks"]
    
    page_data = {
        'page': page_num,
        'text_blocks': [],
        'character_spacing': [],
        'line_spacing': [],
        'font_scaling': [],
        'field_positions': []
    }
    
    prev_line_y1 = None
    
    for block in blocks:
        if "lines" not in block:
            continue
        
        for line_idx, line in enumerate(block["lines"]):
            line_bbox = line['bbox']
            line_text = ""
            
            # Process spans (text segments) in the line
            for span_idx, span in enumerate(line["spans"]):
                text_block = {
                    'page': page_num,
                    'text': span['text'],
                    'bbox': span['bbox'],  # (x0, y0, x1, y1)
                    'font': span['font'],
                    'size': span['size'],
                    'flags': span.get('flags', 0),
                    'color': span.get('color', 0)
                }
                page_data['text_blocks'].append(text_block)
                line_text += span['text']
                
                # Calculate character spacing within this span
                char_spacing = analyze_character_spacing_in_span(span)
                page_data['character_spacing'].extend(char_spacing)
                
                # Font scaling info
                page_data['font_scaling'].append({
                    'page': page_num,
                    'font': span['font'],
                    'size': span['size'],
                    'bbox_width': span['bbox'][2] - span['bbox'][0],
                    'bbox_height': span['bbox'][3] - span['bbox'][1]
                })
            
            # Calculate line spacing (baseline to baseline)
            if prev_line_y1 is not None:
                line_spacing = line_bbox[1] - prev_line_y1  # y0 of current - y1 of previous
                if line_spacing > 0:
                    page_data['line_spacing'].append({
                        'page': page_num,
                        'spacing': round(line_spacing, 2),
                        'prev_y1': round(prev_line_y1, 2),
                        'curr_y0': round(line_bbox[1], 2)
                    })
            
            prev_line_y1 = line_bbox[3]
            
            # Field position (approximate based on text blocks)
            if line_text.strip():
                page_data['field_positions'].append({
                    'page': page_num,
                    'text': line_text.strip(),
                    'x0': round(line_bbox[0], 2),
                    'y0': round(line_bbox[1], 2),
                    'x1': round(line_bbox[2], 2),
                    'y1': round(line_bbox[3], 2),
                    'width': round(line_bbox[2] - line_bbox[0], 2),
                    'height': round(line_bbox[3] - line_bbox[1], 2),
                    'center_x': round((line_bbox[0] + line_bbox[2]) / 2, 2)
                })
    
    return page_data


def analyze_character_spacing_in_span(span: Dict) -> List[Dict]:
    """
    Analyze character spacing within a text span
    
    Args:
        span: Text span dictionary from PyMuPDF
    
    Returns:
        List of character spacing measurements
    """
    text = span['text']
    bbox = span['bbox']
    
    if len(text) <= 1:
        return []
    
    # Approximate character spacing (total width / number of characters)
    total_width = bbox[2] - bbox[0]
    num_chars = len(text)
    avg_char_width = total_width / num_chars if num_chars > 0 else 0
    
    # Calculate spacing between characters (approximate)
    # In real scenarios, this would need more sophisticated analysis
    char_spacings = []
    
    if num_chars > 1:
        # Approximate spacing as average character width
        for i in range(num_chars - 1):
            char_spacings.append({
                'spacing': round(avg_char_width, 2),
                'char_from': text[i] if i < len(text) else '',
                'char_to': text[i+1] if i+1 < len(text) else '',
                'font': span['font'],
                'size': span['size']
            })
    
    return char_spacings


def calculate_average_spacing(spacings: List[Dict]) -> Dict:
    """
    Calculate average spacing metrics
    
    Args:
        spacings: List of spacing measurements
    
    Returns:
        Average spacing statistics
    """
    if not spacings:
        return {'avg': 0, 'min': 0, 'max': 0, 'std': 0}
    
    values = [s['spacing'] for s in spacings if 'spacing' in s]
    
    if not values:
        return {'avg': 0, 'min': 0, 'max': 0, 'std': 0}
    
    return {
        'avg': round(float(np.mean(values)), 2),
        'min': round(float(np.min(values)), 2),
        'max': round(float(np.max(values)), 2),
        'std': round(float(np.std(values)), 2),
        'count': len(values)
    }


def calculate_scaling_ratios(font_data: List[Dict]) -> Dict:
    """
    Calculate font scaling ratios from font data
    
    Args:
        font_data: List of font scaling information
    
    Returns:
        Scaling statistics by font
    """
    if not font_data:
        return {}
    
    # Group by font name
    fonts = {}
    for item in font_data:
        font_name = item['font']
        if font_name not in fonts:
            fonts[font_name] = {
                'sizes': [],
                'widths': [],
                'heights': []
            }
        
        fonts[font_name]['sizes'].append(item['size'])
        fonts[font_name]['widths'].append(item['bbox_width'])
        fonts[font_name]['heights'].append(item['bbox_height'])
    
    # Calculate statistics per font
    scaling_stats = {}
    for font_name, data in fonts.items():
        scaling_stats[font_name] = {
            'avg_size': round(float(np.mean(data['sizes'])), 2),
            'min_size': round(float(np.min(data['sizes'])), 2),
            'max_size': round(float(np.max(data['sizes'])), 2),
            'avg_width': round(float(np.mean(data['widths'])), 2),
            'avg_height': round(float(np.mean(data['heights'])), 2),
            'occurrences': len(data['sizes'])
        }
    
    return scaling_stats


def get_field_by_text(layout_data: Dict, field_text: str, fuzzy: bool = True) -> List[Dict]:
    """
    Find field positions by text content
    
    Args:
        layout_data: Layout data from extract_master_layout
        field_text: Text to search for
        fuzzy: Allow partial matching
    
    Returns:
        List of matching field positions
    """
    matches = []
    
    for field in layout_data['field_positions']:
        if fuzzy:
            if field_text.lower() in field['text'].lower():
                matches.append(field)
        else:
            if field_text == field['text']:
                matches.append(field)
    
    return matches


def get_field_by_position(layout_data: Dict, x: float, y: float, tolerance: float = 5.0) -> List[Dict]:
    """
    Find fields near a specific position
    
    Args:
        layout_data: Layout data from extract_master_layout
        x: X coordinate
        y: Y coordinate
        tolerance: Search tolerance in points
    
    Returns:
        List of fields near the position
    """
    matches = []
    
    for field in layout_data['field_positions']:
        if (abs(field['x0'] - x) <= tolerance and 
            abs(field['y0'] - y) <= tolerance):
            matches.append(field)
    
    return matches


def is_field_centered(field: Dict, page_width: float, tolerance: float = 2.0) -> bool:
    """
    Check if a field is centered on the page
    
    Args:
        field: Field position dictionary
        page_width: Width of the page
        tolerance: Tolerance in points
    
    Returns:
        True if field is centered
    """
    page_center = page_width / 2
    field_center = field['center_x']
    
    return abs(field_center - page_center) <= tolerance
