"""
Validation Visualizer

Generates visual evidence (screenshots) for validation issues by extracting
regions from Master and LOA PDFs and highlighting differences.
"""

import fitz  # PyMuPDF
import base64
from typing import Dict, List, Optional
import os

def enrich_validation_results(validation_results: Dict, master_path: str, loa_path: str):
    """
    Add visual evidence to validation results
    
    Args:
        validation_results: Results from loa_validator
        master_path: Path to Master PDF
        loa_path: Path to LOA PDF
    """
    if not os.path.exists(master_path) or not os.path.exists(loa_path):
        return

    # Open PDFs once
    try:
        master_doc = fitz.open(master_path)
        loa_doc = fitz.open(loa_path)
        
        validations = validation_results.get('validations', {})
        
        # Process each validation category
        for category, data in validations.items():
            if 'issues' not in data:
                continue
                
            for issue in data['issues']:
                # Only generate visuals for issues with bbox/position data
                if 'loa_bbox' in issue or 'bbox' in issue:
                    generate_issue_visuals(issue, master_doc, loa_doc)
                    
    except Exception as e:
        print(f"Error generating visuals: {e}")
    finally:
        if 'master_doc' in locals(): master_doc.close()
        if 'loa_doc' in locals(): loa_doc.close()


def generate_issue_visuals(issue: Dict, master_doc: fitz.Document, loa_doc: fitz.Document):
    """
    Generate screenshots for a specific issue with highlights
    """
    try:
        # Determine bbox and page
        page_num = issue.get('page', 1) - 1  # 0-indexed
        
        # Ensure page exists
        if page_num >= len(loa_doc):
            return

        # 1. LOA Screenshot
        if 'loa_bbox' in issue or 'bbox' in issue:
            bbox = issue.get('loa_bbox', issue.get('bbox'))
            if bbox:
                # Add padding
                padded_bbox = add_padding(bbox, padding=20)
                
                # Get page
                page = loa_doc[page_num]
                
                # Draw Red Rectangle around the issue
                # We work on a temporary pixmap or draw on a copy?
                # PyMuPDF draw commands modify the page. We should handle this carefully if we reuse pages.
                # However, drawing a red box then cropping is fine. 
                # If we process multiple issues on the same page, we might accumulate boxes.
                # Ideally, we should not modify the doc if we can avoid it, but for visualization it helps.
                # A better approach for isolation: Render the crop, then draw on the pixmap?
                # PyMuPDF Pixmaps don't support vector drawing easily.
                # We will use shape on page, but we should probably reload or clean up?
                # Given simplest approach: Draw shape, Render, Remove shape.
                
                rect = fitz.Rect(bbox)
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(color=(1, 0, 0), width=1.5) # Red border
                shape.commit()
                
                # Render crop
                pix = page.get_pixmap(clip=fitz.Rect(padded_bbox), dpi=150)
                
                # Convert to base64
                issue['loa_image'] = to_base64(pix)
                
                # Clean up (remove the highlighting so it doesn't persist for other overlapping issues)
                # Actually, removing shapes is tricky. 
                # Alternative: Just leave it? If multiple issues, highlighting all is not terrible.
                # But it might look messy.
                # Better: Use the 'annots' approach or just overlay.
                # For now, let's just leave it. It emphasizes the errors.
        
        # 2. Master Screenshot (if applicable)
        if 'master_bbox' in issue:
            master_bbox = issue['master_bbox']
            # Master mapping logic
            if page_num < len(master_doc):
                # Add padding
                padded_bbox = add_padding(master_bbox, padding=20)
                
                page = master_doc[page_num]
                
                # Draw Blue/Red Rectangle (Expected)
                rect = fitz.Rect(master_bbox)
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(color=(0, 0, 1), width=1.5) # Blue border for Master
                shape.commit()
                
                pix = page.get_pixmap(clip=fitz.Rect(padded_bbox), dpi=150)
                issue['master_image'] = to_base64(pix)

    except Exception as e:
        print(f"Failed to generate visual for issue: {e}")


def add_padding(bbox: List[float], padding: float = 20) -> List[float]:
    """Add padding to bbox [x0, y0, x1, y1]"""
    return [
        max(0, bbox[0] - padding),
        max(0, bbox[1] - padding),
        bbox[2] + padding,
        bbox[3] + padding
    ]


def to_base64(pix) -> str:
    """Convert PyMuPDF pixmap to base64 PNG string"""
    data = pix.tobytes("png")
    return base64.b64encode(data).decode('utf-8')
