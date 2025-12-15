import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim
from typing import Tuple, Dict
import base64

def compare_standalone_images(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """
    Comprehensive comparison of two standalone images
    
    Args:
        img1: First image as numpy array
        img2: Second image as numpy array
    
    Returns:
        Dictionary with detailed comparison results and visualizations
    """
    # Ensure images are same size
    if img1.shape != img2.shape:
        # Resize img2 to match img1
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))
    
    results = {}
    
    # 1. SSIM Comparison
    ssim_results = calculate_ssim(img1, img2)
    results['ssim'] = ssim_results
    
    # 2. Histogram Comparison
    hist_results = calculate_histogram_similarity(img1, img2)
    results['histogram'] = hist_results
    
    # 3. Pixel Difference
    pixel_results = calculate_pixel_difference(img1, img2)
    results['pixel_difference'] = pixel_results
    
    # 4. Edge Detection Comparison
    edge_results = compare_edges(img1, img2)
    results['edge_comparison'] = edge_results
    
    # 5. Color Analysis
    color_results = analyze_color_difference(img1, img2)
    results['color_analysis'] = color_results
    
    # 6. Generate visualizations
    results['visualizations'] = generate_visualizations(img1, img2)
    
    # Overall similarity score (weighted average)
    overall = (
        ssim_results['similarity_percentage'] * 0.4 +
        hist_results['similarity_percentage'] * 0.2 +
        (100 - pixel_results['difference_percentage']) * 0.2 +
        edge_results['similarity_percentage'] * 0.2
    )
    results['overall_similarity'] = round(overall, 2)
    
    return results

def calculate_ssim(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """Calculate Structural Similarity Index"""
    # Convert to grayscale if needed
    if len(img1.shape) == 3:
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    else:
        gray1, gray2 = img1, img2
    
    # Calculate SSIM
    similarity_index, diff_image = ssim(gray1, gray2, full=True)
    
    return {
        'ssim_score': round(similarity_index, 4),
        'similarity_percentage': round(similarity_index * 100, 2)
    }

def calculate_histogram_similarity(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """Compare color distributions using histograms"""
    similarities = []
    
    # Convert to RGB if BGR
    if len(img1.shape) == 3:
        for i in range(3):  # For each color channel
            hist1 = cv2.calcHist([img1], [i], None, [256], [0, 256])
            hist2 = cv2.calcHist([img2], [i], None, [256], [0, 256])
            
            # Normalize histograms
            hist1 = cv2.normalize(hist1, hist1).flatten()
            hist2 = cv2.normalize(hist2, hist2).flatten()
            
            # Calculate correlation
            correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
            similarities.append(correlation)
        
        avg_similarity = np.mean(similarities)
    else:
        hist1 = cv2.calcHist([img1], [0], None, [256], [0, 256])
        hist2 = cv2.calcHist([img2], [0], None, [256], [0, 256])
        hist1 = cv2.normalize(hist1, hist1).flatten()
        hist2 = cv2.normalize(hist2, hist2).flatten()
        avg_similarity = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
    
    return {
        'histogram_correlation': round(float(avg_similarity), 4),
        'similarity_percentage': round(float(avg_similarity) * 100, 2)
    }

def calculate_pixel_difference(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """Calculate pixel-level differences"""
    # Convert to grayscale
    if len(img1.shape) == 3:
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    else:
        gray1, gray2 = img1, img2
    
    # Calculate absolute difference
    diff = cv2.absdiff(gray1, gray2)
    
    # Threshold
    _, thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
    
    # Count different pixels
    diff_pixels = np.count_nonzero(thresh)
    total_pixels = thresh.size
    diff_percentage = (diff_pixels / total_pixels) * 100
    
    return {
        'different_pixels': int(diff_pixels),
        'total_pixels': int(total_pixels),
        'difference_percentage': round(diff_percentage, 2)
    }

def compare_edges(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """Compare structural features using edge detection"""
    # Convert to grayscale
    if len(img1.shape) == 3:
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    else:
        gray1, gray2 = img1, img2
    
    # Apply Canny edge detection
    edges1 = cv2.Canny(gray1, 100, 200)
    edges2 = cv2.Canny(gray2, 100, 200)
    
    # Calculate similarity
    edge_diff = cv2.absdiff(edges1, edges2)
    diff_pixels = np.count_nonzero(edge_diff)
    total_pixels = edge_diff.size
    
    similarity = 100 - (diff_pixels / total_pixels * 100)
    
    return {
        'edge_similarity': round(similarity, 2),
        'similarity_percentage': round(similarity, 2),
        'edge_differences': int(diff_pixels)
    }

def analyze_color_difference(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """Analyze color differences"""
    if len(img1.shape) != 3 or len(img2.shape) != 3:
        return {'error': 'Color analysis requires color images'}
    
    # Calculate mean color values
    mean1 = np.mean(img1, axis=(0, 1))
    mean2 = np.mean(img2, axis=(0, 1))
    
    # Calculate color difference
    color_diff = np.abs(mean1 - mean2)
    
    return {
        'mean_color_original': mean1.tolist(),
        'mean_color_comparison': mean2.tolist(),
        'color_difference': color_diff.tolist(),
        'avg_color_difference': round(float(np.mean(color_diff)), 2)
    }

def generate_visualizations(img1: np.ndarray, img2: np.ndarray) -> Dict:
    """Generate visualization images"""
    # Convert to grayscale
    if len(img1.shape) == 3:
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
    else:
        gray1, gray2 = img1, img2
    
    # Absolute difference
    abs_diff = cv2.absdiff(gray1, gray2)
    
    # Heatmap
    heatmap = cv2.applyColorMap(abs_diff, cv2.COLORMAP_JET)
    
    # Threshold difference
    _, thresh = cv2.threshold(abs_diff, 30, 255, cv2.THRESH_BINARY)
    
    # Convert to base64 for web display
    visualizations = {
        'difference_heatmap': image_to_base64(heatmap),
        'threshold_diff': image_to_base64(thresh),
        'absolute_diff': image_to_base64(abs_diff)
    }
    
    return visualizations

def image_to_base64(image: np.ndarray) -> str:
    """Convert numpy image to base64 string"""
    _, buffer = cv2.imencode('.png', image)
    img_str = base64.b64encode(buffer).decode('utf-8')
    return f"data:image/png;base64,{img_str}"

def load_image_from_path(image_path: str) -> np.ndarray:
    """Load image from file path"""
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Failed to load image from {image_path}")
    return img
