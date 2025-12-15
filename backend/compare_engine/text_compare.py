import difflib
from typing import Dict, List

def compare_text(text1: str, text2: str) -> Dict:
    """
    Compare two text strings and identify differences
    
    Args:
        text1: Original text
        text2: Comparison text
    
    Returns:
        Dictionary with comparison results
    """
    # Calculate similarity ratio
    similarity = difflib.SequenceMatcher(None, text1, text2).ratio()
    
    # Get detailed differences
    diff = list(difflib.unified_diff(
        text1.splitlines(keepends=True),
        text2.splitlines(keepends=True),
        lineterm=''
    ))
    
    # Categorize changes
    additions = []
    deletions = []
    modifications = []
    
    for line in diff:
        if line.startswith('+') and not line.startswith('+++'):
            additions.append(line[1:].strip())
        elif line.startswith('-') and not line.startswith('---'):
            deletions.append(line[1:].strip())
    
    return {
        'similarity_percentage': round(similarity * 100, 2),
        'total_differences': len(additions) + len(deletions),
        'additions': additions,
        'deletions': deletions,
        'diff_output': ''.join(diff)
    }

def compare_text_pages(pages1: List[Dict], pages2: List[Dict]) -> Dict:
    """
    Compare text from multiple pages
    
    Args:
        pages1: List of page text data from first PDF
        pages2: List of page text data from second PDF
    
    Returns:
        Page-by-page comparison results
    """
    results = {
        'page_count_match': len(pages1) == len(pages2),
        'page_count_original': len(pages1),
        'page_count_comparison': len(pages2),
        'page_comparisons': []
    }
    
    max_pages = max(len(pages1), len(pages2))
    
    for i in range(max_pages):
        text1 = pages1[i]['text'] if i < len(pages1) else ""
        text2 = pages2[i]['text'] if i < len(pages2) else ""
        
        page_result = compare_text(text1, text2)
        page_result['page_number'] = i + 1
        
        results['page_comparisons'].append(page_result)
    
    # Calculate overall similarity
    overall_similarity = sum(p['similarity_percentage'] for p in results['page_comparisons']) / max_pages
    results['overall_similarity'] = round(overall_similarity, 2)
    
    return results