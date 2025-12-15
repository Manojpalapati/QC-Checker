"""
Validation Reporter

Generates comprehensive validation reports with severity mapping and
field-level details for Master vs LOA validation results.
"""

from typing import Dict, List
from datetime import datetime
from io import BytesIO
import base64
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


# Severity mapping per specification
SEVERITY_MAPPING = {
    'high': [
        'placement_shift',
        'center_justification_violation',
        'scaling_mismatch'
    ],
    'medium': [
        'line_spacing_variance',
        'character_spacing_variance',
        'uppercase_formatting_violation'
    ],
    'low': [
        'minor_overflow_visual_difference'
    ]
}


def generate_validation_report(validation_results: Dict, job_id: str = None) -> Dict:
    """
    Generate comprehensive validation report
    
    Args:
        validation_results: Results from loa_validator.validate_loa()
        job_id: Optional job identifier
    
    Returns:
        Formatted validation report
    """
    # Collect all issues from all validations
    all_issues = collect_all_issues(validation_results.get('validations', {}))
    
    # Categorize by severity
    issues_by_severity = categorize_by_severity(all_issues)
    
    # Build field-level results
    field_results = build_field_results(all_issues)
    
    # Generate summary
    summary = generate_summary(validation_results, issues_by_severity)
    
    report = {
        'report_id': job_id,
        'timestamp': datetime.now().isoformat(),
        'overall_status': validation_results.get('overall_status', 'unknown'),
        'overall_score': validation_results.get('overall_score', 0),
        'pass_fail_decision': validation_results.get('overall_status') == 'pass',
        'summary': summary,
        'total_issues': len(all_issues),
        'issues_by_severity': {
            'high': len(issues_by_severity.get('high', [])),
            'medium': len(issues_by_severity.get('medium', [])),
            'low': len(issues_by_severity.get('low', []))
        },
        'field_results': field_results,
        'detailed_validations': validation_results.get('validations', {}),
        'tolerances_used': validation_results.get('tolerances_used', {}),
        'field_rules_applied': validation_results.get('field_rules', {})
    }
    
    return report


def collect_all_issues(validations: Dict) -> List[Dict]:
    """
    Collect all issues from all validation categories
    
    Args:
        validations: Validation results dictionary
    
    Returns:
        List of all issues with metadata
    """
    all_issues = []
    
    for validation_type, validation_data in validations.items():
        if 'issues' in validation_data:
            for issue in validation_data['issues']:
                issue_with_meta = issue.copy()
                issue_with_meta['validation_category'] = validation_type
                all_issues.append(issue_with_meta)
    
    return all_issues


def categorize_by_severity(issues: List[Dict]) -> Dict[str, List[Dict]]:
    """
    Categorize issues by severity level
    
    Args:
        issues: List of all issues
    
    Returns:
        Dictionary with issues grouped by severity
    """
    categorized = {
        'high': [],
        'medium': [],
        'low': []
    }
    
    for issue in issues:
        severity = issue.get('severity', 'medium')
        if severity in categorized:
            categorized[severity].append(issue)
        else:
            categorized['medium'].append(issue)
    
    return categorized


def build_field_results(issues: List[Dict]) -> List[Dict]:
    """
    Build field-level validation results
    
    Args:
        issues: List of all issues
    
    Returns:
        List of field results with issues grouped by field
    """
    field_map = {}
    
    for issue in issues:
        field_name = issue.get('field_name', 'unknown_field')
        field_text = issue.get('field_text', '')
        
        # Create unique key for field
        field_key = f"{field_name}_{field_text[:20]}"
        
        if field_key not in field_map:
            field_map[field_key] = {
                'field_name': field_name,
                'field_text': field_text,
                'status': 'pass',
                'issues': []
            }
        
        # Add issue to field
        field_map[field_key]['issues'].append({
            'issue_type': issue.get('issue_type', 'unknown'),
            'expected_behavior': issue.get('expected_behavior', 'N/A'),
            'actual_behavior': issue.get('actual_behavior', str(issue.get('actual_position', 'N/A'))),
            'severity': issue.get('severity', 'medium'),
            'details': issue
        })
        
        # Mark field as failed
        field_map[field_key]['status'] = 'fail'
    
    # Convert to list
    field_results = list(field_map.values())
    
    # Sort by number of issues (most issues first)
    field_results.sort(key=lambda x: len(x['issues']), reverse=True)
    
    return field_results


def generate_summary(validation_results: Dict, issues_by_severity: Dict) -> Dict:
    """
    Generate validation summary
    
    Args:
        validation_results: Full validation results
        issues_by_severity: Issues categorized by severity
    
    Returns:
        Summary dictionary
    """
    validations = validation_results.get('validations', {})
    
    summary = {
        'overall_score': validation_results.get('overall_score', 0),
        'status': validation_results.get('overall_status', 'unknown'),
        'critical_issues': len(issues_by_severity.get('high', [])),
        'warnings': len(issues_by_severity.get('medium', [])),
        'minor_issues': len(issues_by_severity.get('low', [])),
        'validation_scores': {}
    }
    
    # Add individual validation scores
    for validation_type, validation_data in validations.items():
        if 'score' in validation_data:
            summary['validation_scores'][validation_type] = validation_data['score']
    
    # Generate readable message
    score = summary['overall_score']
    if score >= 95:
        summary['message'] = 'Excellent! LOA matches Master artwork with minimal differences.'
    elif score >= 80:
        summary['message'] = 'Good match with minor differences identified.'
    elif score >= 60:
        summary['message'] = 'Moderate differences found. Review recommended.'
    else:
        summary['message'] = 'Significant differences detected. LOA requires corrections.'
    
    return summary


def export_report_json(report: Dict) -> str:
    """
    Export report as JSON string
    
    Args:
        report: Validation report
    
    Returns:
        JSON string
    """
    import json
    return json.dumps(report, indent=2)


def export_report_html(report: Dict) -> str:
    """
    Export report as HTML
    
    Args:
        report: Validation report
    
    Returns:
        HTML string
    """
    # Build HTML report
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>LOA Validation Report - {report['report_id']}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ background: #2c3e50; color: white; padding: 20px; }}
            .pass {{ color: green; font-weight: bold; }}
            .fail {{ color: red; font-weight: bold; }}
            .severity-high {{ background: #e74c3c; color: white; padding: 5px; border-radius: 3px; }}
            .severity-medium {{ background: #f39c12; color: white; padding: 5px; border-radius: 3px; }}
            .severity-low {{ background: #f1c40f; color: black; padding: 5px; border-radius: 3px; }}
            .field {{ border: 1px solid #ddd; margin: 10px 0; padding: 10px; }}
            .score {{ font-size: 48px; font-weight: bold; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>LOA Validation Report</h1>
            <p>Report ID: {report['report_id']}</p>
            <p>Generated: {report['timestamp']}</p>
        </div>
        
        <div class="summary">
            <h2>Overall Result: <span class="{report['overall_status']}">{report['overall_status'].upper()}</span></h2>
            <div class="score">{report['overall_score']}%</div>
            <p>{report['summary']['message']}</p>
        </div>
        
        <div class="issues-summary">
            <h3>Issues Summary</h3>
            <p>High Severity: {report['issues_by_severity']['high']}</p>
            <p>Medium Severity: {report['issues_by_severity']['medium']}</p>
            <p>Low Severity: {report['issues_by_severity']['low']}</p>
        </div>
        
        <div class="field-results">
            <h3>Field-Level Results</h3>
    """
    
    for field in report['field_results']:
        html += f"""
            <div class="field">
                <h4>{field['field_name']}: <span class="{field['status']}">{field['status'].upper()}</span></h4>
                <p>Text: {field['field_text']}</p>
        """
        
        for issue in field['issues']:
            html += f"""
                <div>
                    <span class="severity-{issue['severity']}">{issue['severity'].upper()}</span>
                    <strong>{issue['issue_type']}</strong><br>
                    Expected: {issue['expected_behavior']}<br>
                    Actual: {issue['actual_behavior']}
                </div>
            """
        
        html += "</div>"
    
    html += """
        </div>
    </body>
    </html>
    """
    
    return html


def export_report_docx(report: Dict) -> BytesIO:
    """
    Export report as Word document
    
    Args:
        report: Validation report
    
    Returns:
        BytesIO buffer containing docx file
    """
    doc = Document()
    
    # Title
    title = doc.add_heading('LOA Validation Report', 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Metadata
    doc.add_paragraph(f"Report ID: {report['report_id']}")
    doc.add_paragraph(f"Generated: {report['timestamp']}")
    doc.add_paragraph(f"Overall Score: {report['overall_score']}%")
    
    status_para = doc.add_paragraph()
    status_run = status_para.add_run(f"Status: {report['overall_status'].upper()}")
    status_run.bold = True
    if report['overall_status'] == 'pass':
        status_run.font.color.rgb = RGBColor(0, 128, 0)
    else:
        status_run.font.color.rgb = RGBColor(255, 0, 0)

    doc.add_heading('Executive Summary', level=1)
    doc.add_paragraph(report['summary']['message'])
    
    # Issues Summary Table
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Light Grid Accent 1'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Severity Category'
    hdr_cells[1].text = 'Count'
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'High Severity (Critical)'
    row_cells[1].text = str(report['issues_by_severity']['high'])
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'Medium Severity (Warning)'
    row_cells[1].text = str(report['issues_by_severity']['medium'])
    
    row_cells = table.add_row().cells
    row_cells[0].text = 'Low Severity (Minor)'
    row_cells[1].text = str(report['issues_by_severity']['low'])

    doc.add_heading('Detailed Findings', level=1)
    
    for field in report['field_results']:
        if not field['issues']:
            continue
            
        field_head = doc.add_heading(f"Field: {field['field_name']}", level=2)
        doc.add_paragraph(f"Text Content: {field['field_text']}")
        
        # Issues table for this field
        issue_table = doc.add_table(rows=1, cols=3)
        issue_table.style = 'Table Grid'
        hdr = issue_table.rows[0].cells
        hdr[0].text = 'Severity'
        hdr[1].text = 'Issue Type'
        hdr[2].text = 'Details'
        
        for issue in field['issues']:
            row = issue_table.add_row().cells
            
            # Severity
            severity_run = row[0].paragraphs[0].add_run(issue['severity'].upper())
            if issue['severity'] == 'high':
                severity_run.bold = True
                severity_run.font.color.rgb = RGBColor(255, 0, 0)
            elif issue['severity'] == 'medium':
                severity_run.font.color.rgb = RGBColor(255, 165, 0)
                
            # Type
            row[1].text = issue['issue_type']
            
            # Details + Visuals
            cell_p = row[2].paragraphs[0]
            cell_p.add_run(f"Expected: {issue['expected_behavior']}\nActual: {issue['actual_behavior']}\n")
            
            # Add images if available
            if 'loa_image' in issue:
                try:
                    # LOA Screenshot
                    cell_p.add_run("\nActual (LOA):\n")
                    img_bytes = base64.b64decode(issue['loa_image'])
                    row[2].add_paragraph().add_run().add_picture(BytesIO(img_bytes), width=Inches(1.5))
                except Exception as e:
                    print(f"Error adding LOA image: {e}")

            if 'master_image' in issue:
                try:
                    # Master Screenshot
                    cell_p.add_run("\nExpected (Master):\n")
                    img_bytes = base64.b64decode(issue['master_image'])
                    row[2].add_paragraph().add_run().add_picture(BytesIO(img_bytes), width=Inches(1.5))
                except Exception as e:
                    print(f"Error adding Master image: {e}")

    # Save to buffer
    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer


def get_critical_issues(report: Dict) -> List[Dict]:
    """
    Get only high severity issues
    
    Args:
        report: Validation report
    
    Returns:
        List of critical issues
    """
    critical = []
    
    for field in report.get('field_results', []):
        for issue in field.get('issues', []):
            if issue.get('severity') == 'high':
                critical.append({
                    'field': field['field_name'],
                    'issue': issue['issue_type'],
                    'details': issue
                })
    
    return critical
