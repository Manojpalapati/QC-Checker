import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim

def compare_images(img1: np.ndarray, img2: np.ndarray) -> dict:
    """
    Compare two images and calculate differences
    
    Args:
        img1: First image as numpy array
        img2: Second image as numpy array
    
    Returns:
        Dictionary with comparison metrics and difference image
    """
    # Ensure images are same size
    if img1.shape != img2.shape:
        # Resize img2 to match img1
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))
    
    # Convert to grayscale for SSIM
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY) if len(img1.shape) == 3 else img1
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY) if len(img2.shape) == 3 else img2
    
    # Calculate SSIM
    similarity_index, diff_image = ssim(gray1, gray2, full=True)
    diff_image = (diff_image * 255).astype("uint8")
    
    # Calculate absolute difference
    abs_diff = cv2.absdiff(gray1, gray2)
    
    # Threshold to get binary difference
    _, thresh = cv2.threshold(abs_diff, 30, 255, cv2.THRESH_BINARY)
    
    # Count different pixels
    diff_pixels = np.count_nonzero(thresh)
    total_pixels = thresh.size
    diff_percentage = (diff_pixels / total_pixels) * 100
    
    # Create colored heatmap for visualization
    heatmap = cv2.applyColorMap(abs_diff, cv2.COLORMAP_JET)
    
    return {
        'ssim': round(similarity_index, 4),
        'similarity_percentage': round(similarity_index * 100, 2),
        'different_pixels': int(diff_pixels),
        'total_pixels': int(total_pixels),
        'difference_percentage': round(diff_percentage, 2),
        'diff_image': diff_image,
        'heatmap': heatmap,
        'threshold_diff': thresh
    }

def compare_image_pages(images1: list, images2: list) -> dict:
    """
    Compare multiple pages of images
    
    Args:
        images1: List of images from first PDF
        images2: List of images from second PDF
    
    Returns:
        Page-by-page image comparison results
    """
    results = {
        'page_count_match': len(images1) == len(images2),
        'page_count_original': len(images1),
        'page_count_comparison': len(images2),
        'page_comparisons': []
    }
    
    max_pages = max(len(images1), len(images2))
    
    for i in range(min(len(images1), len(images2))):
        comparison = compare_images(images1[i], images2[i])
        comparison['page_number'] = i + 1
        
        # Don't include full images in results, just metrics
        comparison.pop('diff_image', None)
        comparison.pop('heatmap', None)
        comparison.pop('threshold_diff', None)
        
        results['page_comparisons'].append(comparison)
    
    # Calculate overall metrics
    if results['page_comparisons']:
        avg_ssim = sum(p['ssim'] for p in results['page_comparisons']) / len(results['page_comparisons'])
        avg_diff = sum(p['difference_percentage'] for p in results['page_comparisons']) / len(results['page_comparisons'])
        
        results['overall_ssim'] = round(avg_ssim, 4)
        results['overall_difference_percentage'] = round(avg_diff, 2)
    
    return results