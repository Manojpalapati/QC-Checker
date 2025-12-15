"""
Annotation PDF Parser

Parses formatting and layout rules from Annotation PDF including:
- Field justification rules (left/center/right)
- Uppercase formatting requirements
- Overflow behavior (wrap/truncate/shrink)
- Dynamic movement rules
"""

import fitz  # PyMuPDF
import re
from typing import Dict, List, Optional


# Default field rules based on specification
DEFAULT_FIELD_RULES = {
    "country_origin_english": {
        "expected_alignment": "center",
        "formatting": ["uppercase", "shrink_horizontally"]
    },
    "care_module": {
        "expected_alignment": "center",
        "overflow_behavior": "wrap_to_next_line"
    },
    "care_symbol": {
        "expected_behavior": "dynamic_vertical_movement"
    },
    "user_defined_01": {
        "expected_alignment": "center"
    },
    "user_defined_02": {
        "expected_alignment": "center",
        "formatting": ["uppercase"]
    },
    "print_label_01": {
        "expected_alignment": "center"
    },
    "print_label_02": {
        "expected_alignment": "center",
        "overflow_behavior": "wrap_to_next_line"
    }
}


def parse_annotation_pdf(pdf_path: str, use_defaults: bool = True) -> Dict:
    """
    Parse formatting rules from Annotation PDF
    
    Args:
        pdf_path: Path to Annotation PDF
        use_defaults: Use default field rules if true
    
    Returns:
        Dictionary of field rules
    """
    try:
        pdf_document = fitz.open(pdf_path)
        
        # Extract text from annotation PDF
        annotation_text = ""
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            annotation_text += page.get_text()
        
        pdf_document.close()
        
        # Parse rules from text
        field_rules = extract_rules_from_text(annotation_text)
        
        # Merge with defaults if requested
        if use_defaults:
            final_rules = DEFAULT_FIELD_RULES.copy()
            final_rules.update(field_rules)
            return final_rules
        
        return field_rules
    
    except Exception as e:
        # If parsing fails, return default rules
        if use_defaults:
            return DEFAULT_FIELD_RULES
        raise Exception(f"Error parsing annotation PDF: {str(e)}")


def extract_rules_from_text(text: str) -> Dict:
    """
    Extract formatting rules from annotation text
    
    Args:
        text: Text extracted from annotation PDF
    
    Returns:
        Dictionary of field rules
    """
    rules = {}
    
    # Look for common patterns in annotation text
    # Pattern: "field_name: center, uppercase"
    # Pattern: "field_name - CENTER ALIGNED, SHRINK IF OVERFLOW"
    
    # Normalize text
    text = text.lower()
    
    # Extract field definitions
    field_patterns = [
        r"(\w+):\s*([^\n]+)",
        r"(\w+)\s*-\s*([^\n]+)",
        r"field:\s*(\w+)\s*,\s*([^\n]+)"
    ]
    
    for pattern in field_patterns:
        matches = re.findall(pattern, text)
        for field_name, rule_text in matches:
            if field_name not in rules:
                rules[field_name] = {}
            
            # Parse alignment
            if 'center' in rule_text:
                rules[field_name]['expected_alignment'] = 'center'
            elif 'left' in rule_text:
                rules[field_name]['expected_alignment'] = 'left'
            elif 'right' in rule_text:
                rules[field_name]['expected_alignment'] = 'right'
            
            # Parse formatting
            formatting = []
            if 'uppercase' in rule_text or 'upper case' in rule_text:
                formatting.append('uppercase')
            if 'shrink' in rule_text:
                formatting.append('shrink_horizontally')
            if 'bold' in rule_text:
                formatting.append('bold')
            
            if formatting:
                rules[field_name]['formatting'] = formatting
            
            # Parse overflow behavior
            if 'wrap' in rule_text:
                rules[field_name]['overflow_behavior'] = 'wrap_to_next_line'
            elif 'truncate' in rule_text:
                rules[field_name]['overflow_behavior'] = 'truncate'
            elif 'shrink' in rule_text:
                rules[field_name]['overflow_behavior'] = 'shrink'
            
            # Parse dynamic behavior
            if 'dynamic' in rule_text:
                if 'vertical' in rule_text:
                    rules[field_name]['expected_behavior'] = 'dynamic_vertical_movement'
                elif 'horizontal' in rule_text:
                    rules[field_name]['expected_behavior'] = 'dynamic_horizontal_movement'
    
    return rules


def get_field_rule(field_name: str, rules: Dict) -> Optional[Dict]:
    """
    Get rules for a specific field
    
    Args:
        field_name: Name of the field
        rules: Full rules dictionary
    
    Returns:
        Field rules or None if not found
    """
    # Try exact match
    if field_name in rules:
        return rules[field_name]
    
    # Try case-insensitive match
    field_name_lower = field_name.lower()
    for key, value in rules.items():
        if key.lower() == field_name_lower:
            return value
    
    # Try partial match
    for key, value in rules.items():
        if field_name_lower in key.lower() or key.lower() in field_name_lower:
            return value
    
    return None


def validate_field_against_rules(field_data: Dict, rules: Dict) -> List[Dict]:
    """
    Validate a field against its rules
    
    Args:
        field_data: Field data with text and position
        rules: Rules for this field
    
    Returns:
        List of violations
    """
    violations = []
    
    if not rules:
        return violations
    
    # Check alignment
    if 'expected_alignment' in rules:
        expected = rules['expected_alignment']
        # This needs actual page width and field position to determine
        # Will be implemented in loa_validator.py
        pass
    
    # Check formatting
    if 'formatting' in rules:
        if 'uppercase' in rules['formatting']:
            if field_data.get('text', '') != field_data.get('text', '').upper():
                violations.append({
                    'rule': 'uppercase_formatting',
                    'expected': 'All uppercase',
                    'actual': field_data.get('text', '')
                })
    
    return violations


def build_field_rule_map(rules: Dict) -> Dict:
    """
    Build a comprehensive field -> rules mapping
    
    Args:
        rules: Raw rules dictionary
    
    Returns:
        Structured field rule map
    """
    field_map = {}
    
    for field_name, field_rules in rules.items():
        field_map[field_name] = {
            'alignment': field_rules.get('expected_alignment', 'left'),
            'formatting': field_rules.get('formatting', []),
            'overflow': field_rules.get('overflow_behavior', 'none'),
            'dynamic': field_rules.get('expected_behavior', 'static'),
            'rules': field_rules
        }
    
    return field_map


def get_all_field_names(rules: Dict) -> List[str]:
    """
    Get list of all field names from rules
    
    Args:
        rules: Rules dictionary
    
    Returns:
        List of field names
    """
    return list(rules.keys())


def get_fields_by_alignment(rules: Dict, alignment: str) -> List[str]:
    """
    Get all fields with specific alignment
    
    Args:
        rules: Rules dictionary
        alignment: Alignment type (center/left/right)
    
    Returns:
        List of field names
    """
    matching_fields = []
    
    for field_name, field_rules in rules.items():
        if field_rules.get('expected_alignment') == alignment:
            matching_fields.append(field_name)
    
    return matching_fields


def get_fields_with_uppercase(rules: Dict) -> List[str]:
    """
    Get all fields requiring uppercase formatting
    
    Args:
        rules: Rules dictionary
    
    Returns:
        List of field names
    """
    matching_fields = []
    
    for field_name, field_rules in rules.items():
        formatting = field_rules.get('formatting', [])
        if 'uppercase' in formatting:
            matching_fields.append(field_name)
    
    return matching_fields
