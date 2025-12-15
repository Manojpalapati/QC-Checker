"""
LOA Validator

Main validation engine that compares LOA PDF against:
- Master PDF (for spacing, scaling, positioning)
- Annotation PDF (for justification and formatting rules)

Performs comprehensive validation with configurable tolerances.
"""

import fitz  # PyMuPDF
import numpy as np
from typing import Dict, List, Optional
from . import layout_analyzer
from . import annotation_parser


# Default tolerance configuration
DEFAULT_TOLERANCES = {
    'placement_pt': 1.0,          # ±1.0 point for placement
    'character_spacing_pct': 0.05,  # ±5% for character spacing
    'line_spacing_pct': 0.05,     # ±5% for line spacing
    'font_scaling_pct': 0.03,     # ±3% for font scaling
}


def validate_loa(loa_path: str, master_path: str, annotation_path: str, 
                 config: Optional[Dict] = None) -> Dict:
    """
    Comprehensive LOA validation against Master and Annotation PDFs
    
    Args:
        loa_path: Path to LOA PDF (validation target)
        master_path: Path to Master PDF (golden reference)
        annotation_path: Path to Annotation PDF (rule authority)
        config: Optional configuration with custom tolerances
    
    Returns:
        Comprehensive validation results
    """
    # Merge config with defaults
    tolerances = DEFAULT_TOLERANCES.copy()
    if config and 'tolerances' in config:
        tolerances.update(config['tolerances'])
    
    try:
        # Extract layout from Master (golden reference)
        master_layout = layout_analyzer.extract_master_layout(master_path)
        
        # Extract layout from LOA (validation target)
        loa_layout = layout_analyzer.extract_master_layout(loa_path)
        
        # Parse rules from Annotation PDF
        field_rules = annotation_parser.parse_annotation_pdf(annotation_path)
        
        # Perform validations
        validation_results = {
            'placement': validate_placement(loa_layout, master_layout, tolerances),
            'character_spacing': validate_character_spacing(loa_layout, master_layout, tolerances),
            'line_spacing': validate_line_spacing(loa_layout, master_layout, tolerances),
            'font_scaling': validate_font_scaling(loa_layout, master_layout, tolerances),
            'justification': validate_justification(loa_layout, field_rules, master_path),
            'field_rules': validate_field_rules(loa_layout, field_rules)
        }
        
        # Calculate overall validation score
        overall_score = calculate_overall_score(validation_results)
        
        return {
            'overall_score': overall_score,
            'overall_status': 'pass' if overall_score >= 95 else 'fail',
            'validations': validation_results,
            'tolerances_used': tolerances,
            'field_rules': field_rules
        }
    
    except Exception as e:
        return {
            'error': str(e),
            'overall_status': 'error'
        }


def validate_placement(loa_layout: Dict, master_layout: Dict, tolerances: Dict) -> Dict:
    """
    Validate field placement against Master with ±1.0pt tolerance
    
    Args:
        loa_layout: LOA layout data
        master_layout: Master layout data
        tolerances: Tolerance configuration
    
    Returns:
        Placement validation results
    """
    tolerance = tolerances['placement_pt']
    issues = []
    
    loa_fields = loa_layout['field_positions']
    master_fields = master_layout['field_positions']
    
    max_fields = min(len(loa_fields), len(master_fields))
    matched = 0
    
    for i in range(max_fields):
        loa_field = loa_fields[i]
        master_field = master_fields[i]
        
        # Calculate position differences
        x_diff = abs(loa_field['x0'] - master_field['x0'])
        y_diff = abs(loa_field['y0'] - master_field['y0'])
        
        # Check if within tolerance
        if x_diff > tolerance or y_diff > tolerance:
            issues.append({
                'field_index': i,
                'field_text': loa_field['text'][:50],
                'master_text': master_field['text'][:50],
                'x_offset': round(x_diff, 2),
                'y_offset': round(y_diff, 2),
                'loa_position': (loa_field['x0'], loa_field['y0']),
                'master_position': (master_field['x0'], master_field['y0']),
                'loa_bbox': [loa_field['x0'], loa_field['y0'], loa_field['x1'], loa_field['y1']],
                'master_bbox': [master_field['x0'], master_field['y0'], master_field['x1'], master_field['y1']],
                'page': loa_field.get('page', 1),
                'severity': 'high' if max(x_diff, y_diff) > tolerance * 2 else 'medium'
            })
        else:
            matched += 1
    
    score = (matched / max_fields * 100) if max_fields > 0 else 100
    
    return {
        'score': round(score, 2),
        'total_fields': max_fields,
        'matched_fields': matched,
        'misaligned_fields': len(issues),
        'issues': issues,
        'tolerance_used': tolerance
    }


def validate_character_spacing(loa_layout: Dict, master_layout: Dict, tolerances: Dict) -> Dict:
    """
    Validate character spacing against Master with ±5% tolerance
    
    Args:
        loa_layout: LOA layout data
        master_layout: Master layout data
        tolerances: Tolerance configuration
    
    Returns:
        Character spacing validation results
    """
    tolerance_pct = tolerances['character_spacing_pct']
    issues = []
    
    master_avg = master_layout['avg_char_spacing']['avg']
    loa_avg = loa_layout['avg_char_spacing']['avg']
    
    if master_avg == 0:
        return {'score': 100, 'issues': [], 'message': 'No character spacing to validate'}
    
    # Calculate percentage difference
    diff_pct = abs(loa_avg - master_avg) / master_avg
    
    if diff_pct > tolerance_pct:
        issues.append({
            'issue_type': 'character_spacing_variance',
            'master_avg': master_avg,
            'loa_avg': loa_avg,
            'difference_pct': round(diff_pct * 100, 2),
            'tolerance_pct': round(tolerance_pct * 100, 2),
            'severity': 'high' if diff_pct > tolerance_pct * 2 else 'medium'
        })
    
    score = max(0, 100 - (diff_pct / tolerance_pct * 100))
    
    return {
        'score': round(score, 2),
        'master_avg_spacing': master_avg,
        'loa_avg_spacing': loa_avg,
        'difference_pct': round(diff_pct * 100, 2),
        'issues': issues,
        'tolerance_used': tolerance_pct
    }


def validate_line_spacing(loa_layout: Dict, master_layout: Dict, tolerances: Dict) -> Dict:
    """
    Validate line spacing against Master with ±5% tolerance
    
    Args:
        loa_layout: LOA layout data
        master_layout: Master layout data
        tolerances: Tolerance configuration
    
    Returns:
        Line spacing validation results
    """
    tolerance_pct = tolerances['line_spacing_pct']
    issues = []
    
    master_avg = master_layout['avg_line_spacing']['avg']
    loa_avg = loa_layout['avg_line_spacing']['avg']
    
    if master_avg == 0:
        return {'score': 100, 'issues': [], 'message': 'No line spacing to validate'}
    
    # Calculate percentage difference
    diff_pct = abs(loa_avg - master_avg) / master_avg
    
    if diff_pct > tolerance_pct:
        issues.append({
            'issue_type': 'line_spacing_variance',
            'master_avg': master_avg,
            'loa_avg': loa_avg,
            'difference_pct': round(diff_pct * 100, 2),
            'tolerance_pct': round(tolerance_pct * 100, 2),
            'severity': 'medium'
        })
    
    score = max(0, 100 - (diff_pct / tolerance_pct * 100))
    
    return {
        'score': round(score, 2),
        'master_avg_spacing': master_avg,
        'loa_avg_spacing': loa_avg,
        'difference_pct': round(diff_pct * 100, 2),
        'issues': issues,
        'tolerance_used': tolerance_pct
    }


def validate_font_scaling(loa_layout: Dict, master_layout: Dict, tolerances: Dict) -> Dict:
    """
    Validate font scaling against Master with ±3% tolerance
    
    Args:
        loa_layout: LOA layout data
        master_layout: Master layout data
        tolerances: Tolerance configuration
    
    Returns:
        Font scaling validation results
    """
    tolerance_pct = tolerances['font_scaling_pct']
    issues = []
    
    master_scaling = master_layout['scaling_ratios']
    loa_scaling = loa_layout['scaling_ratios']
    
    # Compare font sizes for common fonts
    common_fonts = set(master_scaling.keys()) & set(loa_scaling.keys())
    
    if not common_fonts:
        return {'score': 50, 'issues': [{'message': 'No common fonts found'}]}
    
    matched = 0
    total = len(common_fonts)
    
    for font in common_fonts:
        master_size = master_scaling[font]['avg_size']
        loa_size = loa_scaling[font]['avg_size']
        
        if master_size == 0:
            continue
        
        diff_pct = abs(loa_size - master_size) / master_size
        
        if diff_pct > tolerance_pct:
            issues.append({
                'issue_type': 'scaling_mismatch',
                'font': font,
                'master_size': master_size,
                'loa_size': loa_size,
                'difference_pct': round(diff_pct * 100, 2),
                'severity': 'high' if diff_pct > tolerance_pct * 2 else 'medium'
            })
        else:
            matched += 1
    
    score = (matched / total * 100) if total > 0 else 100
    
    return {
        'score': round(score, 2),
        'common_fonts': list(common_fonts),
        'matched_fonts': matched,
        'scaling_issues': len(issues),
        'issues': issues,
        'tolerance_used': tolerance_pct
    }


def validate_justification(loa_layout: Dict, field_rules: Dict, master_path: str) -> Dict:
    """
    Validate field justification against annotation rules
    
    Args:
        loa_layout: LOA layout data
        field_rules: Field rules from annotation PDF
        master_path: Path to master PDF (for page width)
    
    Returns:
        Justification validation results
    """
    issues = []
    
    # Get page width from master
    try:
        pdf_doc = fitz.open(master_path)
        page_width = pdf_doc[0].rect.width if len(pdf_doc) > 0 else 0
        pdf_doc.close()
    except:
        page_width = 612  # Default letter size width
    
    # Get center-aligned fields from rules
    center_fields = annotation_parser.get_fields_by_alignment(field_rules, 'center')
    
    checked = 0
    violations = 0
    
    for field_pos in loa_layout['field_positions']:
        field_text = field_pos['text'].strip()
        
        # Try to match field with rules
        for rule_field in center_fields:
            if rule_field.lower() in field_text.lower() or field_text.lower() in rule_field.lower():
                checked += 1
                
                # Check if field is centered
                if not layout_analyzer.is_field_centered(field_pos, page_width, tolerance=2.0):
                    violations += 1
                    issues.append({
                        'issue_type': 'center_justification_violation',
                        'field_name': rule_field,
                        'field_text': field_text,
                        'expected_behavior': 'center aligned',
                        'actual_position': field_pos['center_x'],
                        'page_center': page_width / 2,
                        'offset': round(field_pos['center_x'] - page_width / 2, 2),
                        'bbox': [field_pos['x0'], field_pos['y0'], field_pos['x1'], field_pos['y1']],
                        'page': field_pos.get('page', 1),
                        'severity': 'high'
                    })
    
    score = ((checked - violations) / checked * 100) if checked > 0 else 100
    
    return {
        'score': round(score, 2),
        'fields_checked': checked,
        'violations': violations,
        'issues': issues
    }


def validate_field_rules(loa_layout: Dict, field_rules: Dict) -> Dict:
    """
    Validate formatting rules (uppercase, overflow, etc.)
    
    Args:
        loa_layout: LOA layout data
        field_rules: Field rules from annotation PDF
    
    Returns:
        Field rule validation results
    """
    issues = []
    
    # Get fields requiring uppercase
    uppercase_fields = annotation_parser.get_fields_with_uppercase(field_rules)
    
    checked = 0
    violations = 0
    
    for field_pos in loa_layout['field_positions']:
        field_text = field_pos['text'].strip()
        
        # Check if field should be uppercase
        for rule_field in uppercase_fields:
            if rule_field.lower() in field_text.lower():
                checked += 1
                
                # Check if text is uppercase
                if field_text != field_text.upper():
                    violations += 1
                    issues.append({
                        'issue_type': 'uppercase_formatting_violation',
                        'field_name': rule_field,
                        'expected_behavior': 'all uppercase',
                        'actual_behavior': field_text,
                        'severity': 'medium'
                    })
    
    score = ((checked - violations) / checked * 100) if checked > 0 else 100
    
    return {
        'score': round(score, 2),
        'fields_checked': checked,
        'violations': violations,
        'issues': issues
    }


def calculate_overall_score(validation_results: Dict) -> float:
    """
    Calculate overall validation score
    
    Args:
        validation_results: All validation results
    
    Returns:
        Overall score (0-100)
    """
    weights = {
        'placement': 0.30,
        'character_spacing': 0.15,
        'line_spacing': 0.15,
        'font_scaling': 0.20,
        'justification': 0.15,
        'field_rules': 0.05
    }
    
    total_score = 0
    for key, weight in weights.items():
        if key in validation_results and 'score' in validation_results[key]:
            total_score += validation_results[key]['score'] * weight
    
    return round(total_score, 2)
