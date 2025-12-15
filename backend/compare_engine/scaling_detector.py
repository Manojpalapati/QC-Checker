import fitz  # PyMuPDF
import numpy as np

def extract_image_info(pdf_path):
    """
    Extract image dimensions and scaling information
    
    Returns:
        List of image metadata
    """
    images = []
    
    try:
        pdf_document = fitz.open(pdf_path)
        
        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            image_list = page.get_images()
            
            for img_index, img in enumerate(image_list):
                xref = img[0]
                
                # Get image bbox on page
                img_rects = page.get_image_rects(xref)
                
                if img_rects:
                    for rect in img_rects:
                        images.append({
                            'page': page_num + 1,
                            'width': round(rect.width, 2),
                            'height': round(rect.height, 2),
                            'aspect_ratio': round(rect.width / rect.height, 3) if rect.height > 0 else 0,
                            'x': round(rect.x0, 2),
                            'y': round(rect.y0, 2)
                        })
        
        pdf_document.close()
        return images
    
    except Exception as e:
        raise Exception(f"Error extracting images: {str(e)}")

def compare_scaling(pdf_path1, pdf_path2, tolerance=0.05):
    """
    Compare scaling and dimensions between two PDFs
    
    Args:
        pdf_path1: Path to first PDF
        pdf_path2: Path to second PDF
        tolerance: Acceptable scaling difference ratio (default 5%)
    
    Returns:
        Scaling comparison results
    """
    images1 = extract_image_info(pdf_path1)
    images2 = extract_image_info(pdf_path2)
    
    scaling_issues = []
    
    max_images = min(len(images1), len(images2))
    
    for i in range(max_images):
        img1 = images1[i]
        img2 = images2[i]
        
        # Calculate scaling factors
        width_scale = img2['width'] / img1['width'] if img1['width'] > 0 else 0
        height_scale = img2['height'] / img1['height'] if img1['height'] > 0 else 0
        
        # Check if scaling differs from 1.0 beyond tolerance
        width_diff = abs(width_scale - 1.0)
        height_diff = abs(height_scale - 1.0)
        
        if width_diff > tolerance or height_diff > tolerance:
            scaling_issues.append({
                'image_index': i,
                'page': img1['page'],
                'original_dimensions': f"{img1['width']}x{img1['height']}",
                'comparison_dimensions': f"{img2['width']}x{img2['height']}",
                'width_scale': round(width_scale, 3),
                'height_scale': round(height_scale, 3),
                'aspect_ratio_original': img1['aspect_ratio'],
                'aspect_ratio_comparison': img2['aspect_ratio']
            })
    
    scaling_score = 100 - (len(scaling_issues) / max_images * 100) if max_images > 0 else 100
    
    return {
        'scaling_score': round(scaling_score, 2),
        'total_images_compared': max_images,
        'total_images_original': len(images1),
        'total_images_comparison': len(images2),
        'scaling_issues': len(scaling_issues),
        'issue_details': scaling_issues[:10],  # Limit to first 10
        'tolerance_used': tolerance
    }