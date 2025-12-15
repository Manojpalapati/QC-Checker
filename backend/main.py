from fastapi import FastAPI, File, UploadFile, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
import shutil
from typing import List
import uuid
from datetime import datetime

# Import comparison engines
from compare_engine.pdf_to_img import convert_pdf_to_images, get_pdf_page_count
from compare_engine.text_extract import extract_text_from_pdf, extract_text_with_positions
from compare_engine.text_compare import compare_text_pages
from compare_engine.image_diff import compare_image_pages
from compare_engine.font_detector import compare_fonts
from compare_engine.alignment_detector import compare_alignment
from compare_engine.spacing_detector import compare_spacing
from compare_engine.scaling_detector import compare_scaling
from compare_engine.standalone_image import compare_standalone_images, load_image_from_path
from compare_engine import layout_analyzer, annotation_parser, loa_validator, validation_reporter, validation_visualizer

# Import Master/LOA validation modules
from compare_engine import loa_validator
from compare_engine import validation_reporter

import cv2
import numpy as np

app = FastAPI(title="TP QC Checker API")

# Configure CORS to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "null"  # For file:// protocol
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create upload directory
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Store comparison results in memory (in production, use a database)
comparison_results = {}

@app.get('/')
def home():
    return {'msg': 'TP QC Checker API', 'version': '1.0.0'}

@app.post('/upload')
async def upload_files(
    original: UploadFile = File(...),
    comparison: UploadFile = File(...)
):
    """
    Upload two PDF files for comparison
    """
    try:
        # Validate file types
        if not original.filename.endswith('.pdf') or not comparison.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Both files must be PDF format")
        
        # Create unique job ID
        job_id = str(uuid.uuid4())
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        os.makedirs(job_dir, exist_ok=True)
        
        # Save uploaded files
        original_path = os.path.join(job_dir, "original.pdf")
        comparison_path = os.path.join(job_dir, "comparison.pdf")
        
        with open(original_path, "wb") as f:
            shutil.copyfileobj(original.file, f)
        
        with open(comparison_path, "wb") as f:
            shutil.copyfileobj(comparison.file, f)
        
        # Get basic info
        original_pages = get_pdf_page_count(original_path)
        comparison_pages = get_pdf_page_count(comparison_path)
        
        return {
            'job_id': job_id,
            'original_filename': original.filename,
            'comparison_filename': comparison.filename,
            'original_pages': original_pages,
            'comparison_pages': comparison_pages,
            'status': 'uploaded'
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/compare/{job_id}')
async def compare_pdfs(job_id: str):
    """
    Run comprehensive comparison on uploaded PDFs
    """
    try:
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        original_path = os.path.join(job_dir, "original.pdf")
        comparison_path = os.path.join(job_dir, "comparison.pdf")
        
        # Verify files exist
        if not os.path.exists(original_path) or not os.path.exists(comparison_path):
            raise HTTPException(status_code=404, detail="Job not found or files missing")
        
        # Run all comparisons
        results = {
            'job_id': job_id,
            'timestamp': datetime.now().isoformat(),
            'comparisons': {}
        }
        
        # 1. Text comparison
        try:
            text1 = extract_text_from_pdf(original_path)
            text2 = extract_text_from_pdf(comparison_path)
            results['comparisons']['text'] = compare_text_pages(text1, text2)
        except Exception as e:
            results['comparisons']['text'] = {'error': str(e)}
        
        # 2. Image comparison
        try:
            images1 = convert_pdf_to_images(original_path)
            images2 = convert_pdf_to_images(comparison_path)
            results['comparisons']['image'] = compare_image_pages(images1, images2)
        except Exception as e:
            results['comparisons']['image'] = {'error': str(e)}
        
        # 3. Font comparison
        try:
            results['comparisons']['font'] = compare_fonts(original_path, comparison_path)
        except Exception as e:
            results['comparisons']['font'] = {'error': str(e)}
        
        # 4. Alignment comparison
        try:
            results['comparisons']['alignment'] = compare_alignment(original_path, comparison_path)
        except Exception as e:
            results['comparisons']['alignment'] = {'error': str(e)}
        
        # 5. Spacing comparison
        try:
            results['comparisons']['spacing'] = compare_spacing(original_path, comparison_path)
        except Exception as e:
            results['comparisons']['spacing'] = {'error': str(e)}
        
        # 6. Scaling comparison
        try:
            results['comparisons']['scaling'] = compare_scaling(original_path, comparison_path)
        except Exception as e:
            results['comparisons']['scaling'] = {'error': str(e)}
        
        # Calculate overall score
        scores = []
        if 'similarity_percentage' in results['comparisons'].get('text', {}):
            scores.append(results['comparisons']['text']['overall_similarity'])
        if 'overall_ssim' in results['comparisons'].get('image', {}):
            scores.append(results['comparisons']['image']['overall_ssim'] * 100)
        if 'alignment_score' in results['comparisons'].get('alignment', {}):
            scores.append(results['comparisons']['alignment']['alignment_score'])
        if 'consistency_score' in results['comparisons'].get('spacing', {}):
            scores.append(results['comparisons']['spacing']['consistency_score'])
        if 'scaling_score' in results['comparisons'].get('scaling', {}):
            scores.append(results['comparisons']['scaling']['scaling_score'])
        
        results['overall_score'] = round(sum(scores) / len(scores), 2) if scores else 0
        results['status'] = 'completed'
        
        # Store results
        comparison_results[job_id] = results
        
        return results
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/report/{job_id}')
async def get_report(job_id: str):
    """
    Retrieve comparison report for a job
    """
    if job_id not in comparison_results:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return comparison_results[job_id]

@app.delete('/cleanup/{job_id}')
async def cleanup_job(job_id: str):
    """
    Delete uploaded files and results for a job
    """
    try:
        # Delete files
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        if os.path.exists(job_dir):
            shutil.rmtree(job_dir)
        
        # Delete results
        if job_id in comparison_results:
            del comparison_results[job_id]
        
        return {'status': 'deleted', 'job_id': job_id}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/upload-images')
async def upload_images(
    original: UploadFile = File(...),
    comparison: UploadFile = File(...)
):
    """
    Upload two images for comparison
    """
    try:
        # Validate file types
        allowed_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif']
        original_ext = os.path.splitext(original.filename)[1].lower()
        comparison_ext = os.path.splitext(comparison.filename)[1].lower()
        
        if original_ext not in allowed_extensions or comparison_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail="Both files must be images (PNG, JPG, JPEG, BMP, TIFF)"
            )
        
        # Create unique job ID
        job_id = str(uuid.uuid4())
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        os.makedirs(job_dir, exist_ok=True)
        
        # Save uploaded files
        original_path = os.path.join(job_dir, f"original{original_ext}")
        comparison_path = os.path.join(job_dir, f"comparison{comparison_ext}")
        
        with open(original_path, "wb") as f:
            shutil.copyfileobj(original.file, f)
        
        with open(comparison_path, "wb") as f:
            shutil.copyfileobj(comparison.file, f)
        
        # Get image dimensions
        img1 = cv2.imread(original_path)
        img2 = cv2.imread(comparison_path)
        
        if img1 is None or img2 is None:
            raise HTTPException(status_code=400, detail="Failed to read one or both images")
        
        return {
            'job_id': job_id,
            'original_filename': original.filename,
            'comparison_filename': comparison.filename,
            'original_dimensions': f"{img1.shape[1]}x{img1.shape[0]}",
            'comparison_dimensions': f"{img2.shape[1]}x{img2.shape[0]}",
            'status': 'uploaded',
            'type': 'image'
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/compare-images/{job_id}')
async def compare_images_endpoint(job_id: str):
    """
    Run comprehensive image comparison
    """
    try:
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        
        # Find image files
        files = os.listdir(job_dir)
        original_file = next((f for f in files if f.startswith('original')), None)
        comparison_file = next((f for f in files if f.startswith('comparison')), None)
        
        if not original_file or not comparison_file:
            raise HTTPException(status_code=404, detail="Image files not found")
        
        original_path = os.path.join(job_dir, original_file)
        comparison_path = os.path.join(job_dir, comparison_file)
        
        # Load images
        img1 = load_image_from_path(original_path)
        img2 = load_image_from_path(comparison_path)
        
        # Run comparison
        results = compare_standalone_images(img1, img2)
        
        # Add job metadata
        results['job_id'] = job_id
        results['timestamp'] = datetime.now().isoformat()
        results['type'] = 'image'
        results['status'] = 'completed'
        
        # Store results
        comparison_results[job_id] = results
        
        return results
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ========== MASTER vs LOA VALIDATION ENDPOINTS ==========

@app.post('/upload-master-loa')
async def upload_master_loa(
    master: UploadFile = File(...),
    annotation: UploadFile = File(...),
    loa: UploadFile = File(...)
):
    """
    Upload three PDFs for Master vs LOA validation:
    - Master: Golden reference for spacing/scaling/positioning
    - Annotation: Rule authority for justification/formatting
    - LOA: Validation target
    """
    try:
        # Validate file types
        if not all(f.filename.endswith('.pdf') for f in [master, annotation, loa]):
            raise HTTPException(status_code=400, detail="All files must be PDF format")
        
        # Create unique job ID
        job_id = str(uuid.uuid4())
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        os.makedirs(job_dir, exist_ok=True)
        
        # Save uploaded files
        master_path = os.path.join(job_dir, "master.pdf")
        annotation_path = os.path.join(job_dir, "annotation.pdf")
        loa_path = os.path.join(job_dir, "loa.pdf")
        
        with open(master_path, "wb") as f:
            shutil.copyfileobj(master.file, f)
        
        with open(annotation_path, "wb") as f:
            shutil.copyfileobj(annotation.file, f)
        
        with open(loa_path, "wb") as f:
            shutil.copyfileobj(loa.file, f)
        
        # Get basic info
        master_pages = get_pdf_page_count(master_path)
        annotation_pages = get_pdf_page_count(annotation_path)
        loa_pages = get_pdf_page_count(loa_path)
        
        return {
            'job_id': job_id,
            'master_filename': master.filename,
            'annotation_filename': annotation.filename,
            'loa_filename': loa.filename,
            'master_pages': master_pages,
            'annotation_pages': annotation_pages,
            'loa_pages': loa_pages,
            'status': 'uploaded',
            'type': 'master_loa_validation'
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/validate-loa/{job_id}')
async def validate_loa_endpoint(job_id: str):
    """
    Run comprehensive Master vs LOA validation
    """
    try:
        job_dir = os.path.join(UPLOAD_DIR, job_id)
        master_path = os.path.join(job_dir, "master.pdf")
        annotation_path = os.path.join(job_dir, "annotation.pdf")
        loa_path = os.path.join(job_dir, "loa.pdf")
        
        # Verify files exist
        if not all(os.path.exists(p) for p in [master_path, annotation_path, loa_path]):
            raise HTTPException(status_code=404, detail="Job not found or files missing")
        
        # Run LOA validation
        validation_results = loa_validator.validate_loa(
            loa_path=loa_path,
            master_path=master_path,
            annotation_path=annotation_path,
            config=None  # Use default tolerances
        )
        
        # Generate Visual Evidence (Screenshots)
        validation_visualizer.enrich_validation_results(
            validation_results,
            master_path=master_path,
            loa_path=loa_path
        )
        
        # Debug: Check if visuals were generated
        print("Visual enrichment complete.")
        
        # Generate comprehensive report
        report = validation_reporter.generate_validation_report(
            validation_results=validation_results,
            job_id=job_id
        )
        
        # Store results
        comparison_results[job_id] = report
        
        return report
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/validation-report/{job_id}')
async def get_validation_report(job_id: str):
    """
    Retrieve Master vs LOA validation report
    """
    if job_id not in comparison_results:
        raise HTTPException(status_code=404, detail="Validation report not found")
    
    return comparison_results[job_id]


@app.get('/validation-report/{job_id}/export/json')
async def export_validation_json(job_id: str):
    """
    Export validation report as JSON
    """
    if job_id not in comparison_results:
        raise HTTPException(status_code=404, detail="Validation report not found")
    
    report_json = validation_reporter.export_report_json(comparison_results[job_id])
    
    return JSONResponse(
        content=report_json,
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=validation-report-{job_id}.json"
        }
    )


@app.get('/validation-report/{job_id}/export/html')
async def export_validation_html(job_id: str):
    """
    Export validation report as HTML
    """
    if job_id not in comparison_results:
        raise HTTPException(status_code=404, detail="Validation report not found")
    
    from fastapi.responses import HTMLResponse
    
    report_html = validation_reporter.export_report_html(comparison_results[job_id])
    
    return HTMLResponse(
        content=report_html,
        headers={
            "Content-Disposition": f"attachment; filename=validation-report-{job_id}.html"
        }
    )


@app.get('/validation-report/{job_id}/export/docx')
async def export_validation_docx(job_id: str):
    """
    Export validation report as Word document
    """
    if job_id not in comparison_results:
        raise HTTPException(status_code=404, detail="Validation report not found")
    
    # Generate docx
    buffer = validation_reporter.export_report_docx(comparison_results[job_id])
    
    # Auto-save to local Downloads folder
    filename = f"validation-report-{job_id}.docx"
    save_to_downloads(filename, buffer.getvalue())
    
    return Response(
        content=buffer.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )

def save_to_downloads(filename: str, content: bytes):
    """Save file to user's Downloads folder"""
    try:
        downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.exists(downloads_path):
            os.makedirs(downloads_path, exist_ok=True)
            
        file_path = os.path.join(downloads_path, filename)
        with open(file_path, "wb") as f:
            f.write(content)
        print(f"File saved to: {file_path}")
    except Exception as e:
        print(f"Failed to save to Downloads: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)