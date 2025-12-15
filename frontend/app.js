console.log('TP QC Checker loaded');

// State management
let currentMode = 'pdf'; // 'pdf' or 'image'

let uploadedFiles = {
    original: null,
    comparison: null
};

let uploadedImages = {
    'image-original': null,
    'image-comparison': null
};

let currentJobId = null;

// Wait for DOM to load
document.addEventListener('DOMContentLoaded', () => {
    initModeToggle();
    initUpload();
    initImageUpload();
    initMasterLoaUpload();
    initResults();
});

function initUpload() {
    const originalDropZone = document.querySelector('[data-target="original"]');
    const comparisonDropZone = document.querySelector('[data-target="comparison"]');
    const originalInput = document.getElementById('original-file');
    const comparisonInput = document.getElementById('comparison-file');
    const compareBtn = document.getElementById('compare-btn');

    // Click to browse
    originalDropZone.addEventListener('click', () => originalInput.click());
    comparisonDropZone.addEventListener('click', () => comparisonInput.click());

    // File input change
    originalInput.addEventListener('change', (e) => handleFileSelect(e.target.files[0], 'original'));
    comparisonInput.addEventListener('change', (e) => handleFileSelect(e.target.files[0], 'comparison'));

    // Drag and drop  
    [originalDropZone, comparisonDropZone].forEach(zone => {
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('drag-over');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('drag-over');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');
            const target = zone.dataset.target;
            handleFileSelect(e.dataTransfer.files[0], target);
        });
    });

    // Remove file buttons
    document.querySelectorAll('.remove-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            removeFile(btn.dataset.target);
        });
    });

    // Compare button
    compareBtn.addEventListener('click', startComparison);
}

function handleFileSelect(file, target) {
    if (!file) return;

    if (file.type !== 'application/pdf') {
        alert('Please select a PDF file');
        return;
    }

    uploadedFiles[target] = file;

    // Update UI
    const dropZone = document.querySelector(`[data-target="${target}"]`).parentElement;
    const fileInfo = document.getElementById(`${target}-info`);
    const filename = document.getElementById(`${target}-filename`);
    const filesize = document.getElementById(`${target}-size`);

    dropZone.querySelector('.drop-zone').style.display = 'none';
    fileInfo.style.display = 'flex';
    filename.textContent = file.name;
    filesize.textContent = formatFileSize(file.size);

    // Check if both files are selected
    checkFilesReady();
}

function removeFile(target) {
    uploadedFiles[target] = null;

    const dropZone = document.querySelector(`[data-target="${target}"]`).parentElement;
    const fileInfo = document.getElementById(`${target}-info`);

    dropZone.querySelector('.drop-zone').style.display = 'flex';
    fileInfo.style.display = 'none';

    // Reset file input
    document.getElementById(`${target}-file`).value = '';

    checkFilesReady();
}

function checkFilesReady() {
    const compareBtn = document.getElementById('compare-btn');
    const bothFilesSelected = uploadedFiles.original && uploadedFiles.comparison;
    compareBtn.disabled = !bothFilesSelected;
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

async function startComparison() {
    const compareBtn = document.getElementById('compare-btn');
    const btnText = compareBtn.querySelector('.btn-text');
    const btnLoader = compareBtn.querySelector('.btn-loader');
    const progressContainer = document.getElementById('upload-progress');
    const progressText = progressContainer.querySelector('.progress-text');

    // Disable button
    compareBtn.disabled = true;
    btnText.style.display = 'none';
    btnLoader.style.display = 'inline-block';
    progressContainer.style.display = 'block';

    try {
        // Step 1: Upload files
        progressText.textContent = 'Uploading files...';
        const formData = new FormData();
        formData.append('original', uploadedFiles.original);
        formData.append('comparison', uploadedFiles.comparison);

        const uploadResponse = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!uploadResponse.ok) throw new Error('Upload failed');
        const uploadData = await uploadResponse.json();
        currentJobId = uploadData.job_id;

        // Step 2: Run comparison
        progressText.textContent = 'Analyzing documents...';
        const compareResponse = await fetch(`${API_BASE_URL}/compare/${currentJobId}`, {
            method: 'POST'
        });

        if (!compareResponse.ok) throw new Error('Comparison failed');
        const results = await compareResponse.json();

        // Step 3: Display results
        progressText.textContent = 'Generating report...';
        displayResults(results);

        // Show results section
        document.getElementById('results-section').style.display = 'block';
        document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });

        progressContainer.style.display = 'none';

    } catch (error) {
        console.error('Comparison error:', error);
        alert('Error during comparison: ' + error.message);
        progressContainer.style.display = 'none';
    } finally {
        // Reset button
        compareBtn.disabled = false;
        btnText.style.display = 'inline';
        btnLoader.style.display = 'none';
    }
}

function displayResults(results) {
    // Overall score
    const overallScore = results.overall_score || 0;
    document.getElementById('overall-score').textContent = Math.round(overallScore);

    // Update score ring
    const scoreProgress = document.getElementById('score-progress');
    scoreProgress.setAttribute('stroke-dasharray', `${overallScore}, 100`);

    // Score description
    const scoreDesc = document.getElementById('score-description');
    if (overallScore >= 95) {
        scoreDesc.textContent = 'Excellent! Documents are nearly identical.';
        scoreDesc.className = 'score-excellent';
    } else if (overallScore >= 80) {
        scoreDesc.textContent = 'Good match with minor differences identified.';
        scoreDesc.className = 'score-good';
    } else if (overallScore >= 60) {
        scoreDesc.textContent = 'Moderate differences found. Review recommended.';
        scoreDesc.className = 'score-warning';
    } else {
        scoreDesc.textContent = 'Significant differences detected.';
        scoreDesc.className = 'score-poor';
    }

    // Text comparison
    if (results.comparisons.text && !results.comparisons.text.error) {
        const textComp = results.comparisons.text;
        document.getElementById('text-score').textContent = Math.round(textComp.overall_similarity) + '%';
        document.getElementById('text-similarity').textContent = textComp.overall_similarity + '%';
        document.getElementById('text-differences').textContent =
            textComp.page_comparisons.reduce((sum, p) => sum + p.total_differences, 0);
    } else {
        document.getElementById('text-score').textContent = 'N/A';
    }

    // Image comparison
    if (results.comparisons.image && !results.comparisons.image.error) {
        const imgComp = results.comparisons.image;
        const ssimPercent = Math.round(imgComp.overall_ssim * 100);
        document.getElementById('image-score').textContent = ssimPercent + '%';
        document.getElementById('image-ssim').textContent = imgComp.overall_ssim.toFixed(4);
        document.getElementById('image-diff').textContent = imgComp.overall_difference_percentage.toFixed(2) + '%';
    } else {
        document.getElementById('image-score').textContent = 'N/A';
    }

    // Font comparison
    if (results.comparisons.font && !results.comparisons.font.error) {
        const fontComp = results.comparisons.font;
        document.getElementById('font-score').textContent = fontComp.fonts_match ? '✓' : '✗';
        document.getElementById('font-match').textContent = fontComp.fonts_match ? 'Yes' : 'No';
        document.getElementById('font-common').textContent = fontComp.common_fonts.length;
    } else {
        document.getElementById('font-score').textContent = 'N/A';
    }

    // Alignment
    if (results.comparisons.alignment && !results.comparisons.alignment.error) {
        const alignComp = results.comparisons.alignment;
        document.getElementById('alignment-score').textContent = Math.round(alignComp.alignment_score) + '%';
        document.getElementById('alignment-value').textContent = alignComp.alignment_score.toFixed(2) + '%';
        document.getElementById('alignment-issues').textContent = alignComp.misaligned_elements;
    } else {
        document.getElementById('alignment-score').textContent = 'N/A';
    }

    // Spacing
    if (results.comparisons.spacing && !results.comparisons.spacing.error) {
        const spaceComp = results.comparisons.spacing;
        document.getElementById('spacing-score').textContent = Math.round(spaceComp.consistency_score) + '%';
        document.getElementById('spacing-consistency').textContent = spaceComp.consistency_score.toFixed(2) + '%';
        document.getElementById('spacing-violations').textContent = spaceComp.inconsistent_spacings;
    } else {
        document.getElementById('spacing-score').textContent = 'N/A';
    }

    // Scaling
    if (results.comparisons.scaling && !results.comparisons.scaling.error) {
        const scaleComp = results.comparisons.scaling;
        document.getElementById('scaling-score').textContent = Math.round(scaleComp.scaling_score) + '%';
        document.getElementById('scaling-value').textContent = scaleComp.scaling_score.toFixed(2) + '%';
        document.getElementById('scaling-issues').textContent = scaleComp.scaling_issues;
    } else {
        document.getElementById('scaling-score').textContent = 'N/A';
    }
}

function initResults() {
    const exportBtn = document.getElementById('export-btn');
    if (exportBtn) {
        exportBtn.addEventListener('click', exportReport);
    }
}

function exportReport() {
    if (!currentJobId) {
        alert('No report available to export');
        return;
    }

    // Fetch full report and export as JSON
    fetch(`${API_BASE_URL}/report/${currentJobId}`)
        .then(res => res.json())
        .then(data => {
            const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `qc-report-${currentJobId}.json`;
            a.click();
            URL.revokeObjectURL(url);
        })
        .catch(err => {
            console.error('Export error:', err);
            alert('Failed to export report');
        });
}

// ===== MODE TOGGLE =====
function initModeToggle() {
    const modeButtons = document.querySelectorAll('.mode-btn');
    const modeHint = document.getElementById('mode-hint');

    modeButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const mode = btn.dataset.mode;
            switchMode(mode);

            // Update active state
            modeButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            // Update hint
            if (mode === 'pdf') {
                modeHint.textContent = 'Compare two PDF documents for quality control';
            } else if (mode === 'image') {
                modeHint.textContent = 'Compare two images with advanced analysis (supports paste)';
            } else if (mode === 'master-loa') {
                modeHint.textContent = 'Validate LOA against Master layout and Annotation rules';
            }
        });
    });
}

function switchMode(mode) {
    currentMode = mode;
    const pdfSection = document.getElementById('upload-section');
    const imageSection = document.getElementById('image-upload-section');
    const masterLoaSection = document.getElementById('master-loa-section');
    const resultsSection = document.getElementById('results-section');

    // Hide all sections first
    pdfSection.style.display = 'none';
    imageSection.style.display = 'none';
    if (masterLoaSection) masterLoaSection.style.display = 'none';

    // Show appropriate section
    if (mode === 'pdf') {
        pdfSection.style.display = 'block';
    } else if (mode === 'image') {
        imageSection.style.display = 'block';
    } else if (mode === 'master-loa') {
        if (masterLoaSection) masterLoaSection.style.display = 'block';
    }

    // Hide results when switching modes
    resultsSection.style.display = 'none';
}

// ===== IMAGE UPLOAD =====
function initImageUpload() {
    const originalDropZone = document.querySelector('[data-target="image-original"]');
    const comparisonDropZone = document.querySelector('[data-target="image-comparison"]');
    const originalInput = document.getElementById('image-original-file');
    const comparisonInput = document.getElementById('image-comparison-file');
    const compareBtn = document.getElementById('compare-images-btn');

    // Click to browse
    originalDropZone.addEventListener('click', () => originalInput.click());
    comparisonDropZone.addEventListener('click', () => comparisonInput.click());

    // File input change
    originalInput.addEventListener('change', (e) => handleImageSelect(e.target.files[0], 'image-original'));
    comparisonInput.addEventListener('change', (e) => handleImageSelect(e.target.files[0], 'image-comparison'));

    // Drag and drop
    [originalDropZone, comparisonDropZone].forEach(zone => {
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('drag-over');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('drag-over');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');
            const target = zone.dataset.target;
            handleImageSelect(e.dataTransfer.files[0], target);
        });
    });

    // Clipboard paste
    let lastPasteTarget = 'image-original';

    document.addEventListener('paste', (e) => {
        if (currentMode !== 'image') return;

        const items = e.clipboardData.items;
        for (let i = 0; i < items.length; i++) {
            if (items[i].type.indexOf('image') !== -1) {
                const blob = items[i].getAsFile();
                handleImageSelect(blob, lastPasteTarget);

                // Toggle target for next paste
                lastPasteTarget = lastPasteTarget === 'image-original' ? 'image-comparison' : 'image-original';
                e.preventDefault();
                break;
            }
        }
    });

    // Remove buttons
    document.querySelectorAll('#image-upload-section .remove-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            removeImage(btn.dataset.target);
        });
    });

    // Compare button
    compareBtn.addEventListener('click', startImageComparison);
}

function handleImageSelect(file, target) {
    if (!file) return;

    if (!file.type.startsWith('image/')) {
        alert('Please select an image file');
        return;
    }

    uploadedImages[target] = file;

    // Create URL for preview
    const reader = new FileReader();
    reader.onload = (e) => {
        const dropZone = document.querySelector(`[data-target="${target}"]`).parentElement;
        const fileInfo = document.getElementById(`${target}-info`);
        const preview = document.getElementById(`${target}-preview`);

        dropZone.querySelector('.drop-zone').style.display = 'none';
        fileInfo.style.display = 'flex';
        preview.src = e.target.result;
    };
    reader.readAsDataURL(file);

    checkImagesReady();
}

function removeImage(target) {
    uploadedImages[target] = null;

    const dropZone = document.querySelector(`[data-target="${target}"]`).parentElement;
    const fileInfo = document.getElementById(`${target}-info`);
    const preview = document.getElementById(`${target}-preview`);

    dropZone.querySelector('.drop-zone').style.display = 'flex';
    fileInfo.style.display = 'none';
    preview.src = '';

    document.getElementById(`${target.replace('image-', '')}-file`).value = '';

    checkImagesReady();
}

function checkImagesReady() {
    const compareBtn = document.getElementById('compare-images-btn');
    const bothImagesSelected = uploadedImages['image-original'] && uploadedImages['image-comparison'];
    compareBtn.disabled = !bothImagesSelected;
}

async function startImageComparison() {
    const compareBtn = document.getElementById('compare-images-btn');
    const btnText = compareBtn.querySelector('.btn-text');
    const btnLoader = compareBtn.querySelector('.btn-loader');
    const progressContainer = document.getElementById('image-upload-progress');
    const progressText = progressContainer.querySelector('.progress-text');

    compareBtn.disabled = true;
    btnText.style.display = 'none';
    btnLoader.style.display = 'inline-block';
    progressContainer.style.display = 'block';

    try {
        // Upload images
        progressText.textContent = 'Uploading images...';
        const formData = new FormData();
        formData.append('original', uploadedImages['image-original']);
        formData.append('comparison', uploadedImages['image-comparison']);

        const uploadResponse = await fetch(`${API_BASE_URL}/upload-images`, {
            method: 'POST',
            body: formData
        });

        if (!uploadResponse.ok) throw new Error('Upload failed');
        const uploadData = await uploadResponse.json();
        currentJobId = uploadData.job_id;

        // Run comparison
        progressText.textContent = 'Analyzing images...';
        const compareResponse = await fetch(`${API_BASE_URL}/compare-images/${currentJobId}`, {
            method: 'POST'
        });

        if (!compareResponse.ok) throw new Error('Comparison failed');
        const results = await compareResponse.json();

        // Display results
        progressText.textContent = 'Generating report...';
        displayImageResults(results);

        document.getElementById('results-section').style.display = 'block';
        document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });

        progressContainer.style.display = 'none';

    } catch (error) {
        console.error('Comparison error:', error);
        alert('Error during comparison: ' + error.message);
        progressContainer.style.display = 'none';
    } finally {
        compareBtn.disabled = false;
        btnText.style.display = 'inline';
        btnLoader.style.display = 'none';
    }
}

function displayImageResults(results) {
    // Overall score
    const overallScore = results.overall_similarity || 0;
    document.getElementById('overall-score').textContent = Math.round(overallScore);

    const scoreProgress = document.getElementById('score-progress');
    scoreProgress.setAttribute('stroke-dasharray', `${overallScore}, 100`);

    // Score description
    const scoreDesc = document.getElementById('score-description');
    if (overallScore >= 95) {
        scoreDesc.textContent = 'Excellent! Images are nearly identical.';
    } else if (overallScore >= 80) {
        scoreDesc.textContent = 'Good match with minor differences.';
    } else if (overallScore >= 60) {
        scoreDesc.textContent = 'Moderate differences found.';
    } else {
        scoreDesc.textContent = 'Significant differences detected.';
    }

    // SSIM
    document.getElementById('text-score').textContent = results.ssim?.similarity_percentage + '%' || 'N/A';
    document.getElementById('text-similarity').textContent = 'SSIM: ' + (results.ssim?.ssim_score || '-');
    document.getElementById('text-differences').textContent = results.pixel_difference?.different_pixels || '-';

    // Histogram
    document.getElementById('image-score').textContent = results.histogram?.similarity_percentage + '%' || 'N/A';
    document.getElementById('image-ssim').textContent = results.histogram?.histogram_correlation || '-';
    document.getElementById('image-diff').textContent = results.pixel_difference?.difference_percentage + '%' || '-';

    // Edge comparison
    document.getElementById('font-score').textContent = results.edge_comparison?.similarity_percentage + '%' || 'N/A';
    document.getElementById('font-match').textContent = 'Edge Similarity';
    document.getElementById('font-common').textContent = results.edge_comparison?.edge_differences || '-';

    // Hide PDF-specific sections
    document.getElementById('alignment-score').textContent = 'N/A';
    document.getElementById('spacing-score').textContent = 'N/A';
    document.getElementById('scaling-score').textContent = 'N/A';

    // Show visualizations if available
    if (results.visualizations) {
        console.log('Visualizations available:', Object.keys(results.visualizations));
        // Could display heatmap here
    }
}

// ===== MASTER vs LOA VALIDATION =====
let uploadedMasterLOA = {
    'master': null,
    'annotation': null,
    'loa': null
};

function initMasterLoaUpload() {
    const masterDropZone = document.querySelector('[data-target="master-pdf"]');
    const annotationDropZone = document.querySelector('[data-target="annotation-pdf"]');
    const loaDropZone = document.querySelector('[data-target="loa-pdf"]');

    if (!masterDropZone || !annotationDropZone || !loaDropZone) {
        console.log('Master/LOA upload section not found in HTML');
        return;
    }

    const masterInput = document.getElementById('master-pdf-file');
    const annotationInput = document.getElementById('annotation-pdf-file');
    const loaInput = document.getElementById('loa-pdf-file');
    const validateBtn = document.getElementById('validate-loa-btn');

    // Click to browse
    masterDropZone.addEventListener('click', () => masterInput.click());
    annotationDropZone.addEventListener('click', () => annotationInput.click());
    loaDropZone.addEventListener('click', () => loaInput.click());

    // File input change
    masterInput.addEventListener('change', (e) => handleMasterLoaFileSelect(e.target.files[0], 'master'));
    annotationInput.addEventListener('change', (e) => handleMasterLoaFileSelect(e.target.files[0], 'annotation'));
    loaInput.addEventListener('change', (e) => handleMasterLoaFileSelect(e.target.files[0], 'loa'));

    // Drag and drop
    [masterDropZone, annotationDropZone, loaDropZone].forEach(zone => {
        zone.addEventListener('dragover', (e) => {
            e.preventDefault();
            zone.classList.add('drag-over');
        });

        zone.addEventListener('dragleave', () => {
            zone.classList.remove('drag-over');
        });

        zone.addEventListener('drop', (e) => {
            e.preventDefault();
            zone.classList.remove('drag-over');
            const target = zone.dataset.target.replace('-pdf', '');
            handleMasterLoaFileSelect(e.dataTransfer.files[0], target);
        });
    });

    // Remove buttons
    document.querySelectorAll('#master-loa-section .remove-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            removeMasterLoaFile(btn.dataset.target.replace('-pdf', ''));
        });
    });

    // Validate button
    if (validateBtn) {
        validateBtn.addEventListener('click', startMasterLoaValidation);
    }
}

function handleMasterLoaFileSelect(file, target) {
    if (!file) return;

    if (!file.name.endsWith('.pdf')) {
        alert('Please select a PDF file');
        return;
    }

    uploadedMasterLOA[target] = file;

    // Update UI
    const dropZone = document.querySelector(`[data-target="${target}-pdf"]`).parentElement;
    const fileInfo = document.getElementById(`${target}-pdf-info`);
    const filename = document.getElementById(`${target}-pdf-filename`);
    const filesize = document.getElementById(`${target}-pdf-size`);

    dropZone.querySelector('.drop-zone').style.display = 'none';
    fileInfo.style.display = 'flex';
    filename.textContent = file.name;
    filesize.textContent = formatFileSize(file.size);

    checkMasterLoaFilesReady();
}

function removeMasterLoaFile(target) {
    uploadedMasterLOA[target] = null;

    const dropZone = document.querySelector(`[data-target="${target}-pdf"]`).parentElement;
    const fileInfo = document.getElementById(`${target}-pdf-info`);

    dropZone.querySelector('.drop-zone').style.display = 'flex';
    fileInfo.style.display = 'none';

    document.getElementById(`${target}-pdf-file`).value = '';

    checkMasterLoaFilesReady();
}

function checkMasterLoaFilesReady() {
    const validateBtn = document.getElementById('validate-loa-btn');
    if (!validateBtn) return;

    const allFilesSelected = uploadedMasterLOA.master &&
        uploadedMasterLOA.annotation &&
        uploadedMasterLOA.loa;
    validateBtn.disabled = !allFilesSelected;
}

async function startMasterLoaValidation() {
    const validateBtn = document.getElementById('validate-loa-btn');
    const btnText = validateBtn.querySelector('.btn-text');
    const btnLoader = validateBtn.querySelector('.btn-loader');
    const progressContainer = document.getElementById('master-loa-progress');
    const progressText = progressContainer.querySelector('.progress-text');

    validateBtn.disabled = true;
    btnText.style.display = 'none';
    btnLoader.style.display = 'inline-block';
    progressContainer.style.display = 'block';

    try {
        // Step 1: Upload files
        progressText.textContent = 'Uploading PDFs...';
        const formData = new FormData();
        formData.append('master', uploadedMasterLOA.master);
        formData.append('annotation', uploadedMasterLOA.annotation);
        formData.append('loa', uploadedMasterLOA.loa);

        const uploadResponse = await fetch(`${API_BASE_URL}/upload-master-loa`, {
            method: 'POST',
            body: formData
        });

        if (!uploadResponse.ok) throw new Error('Upload failed');
        const uploadData = await uploadResponse.json();
        currentJobId = uploadData.job_id;

        // Step 2: Run validation
        progressText.textContent = 'Validating LOA against Master...';
        const validateResponse = await fetch(`${API_BASE_URL}/validate-loa/${currentJobId}`, {
            method: 'POST'
        });

        if (!validateResponse.ok) throw new Error('Validation failed');
        const results = await validateResponse.json();

        // Step 3: Display results
        progressText.textContent = 'Generating validation report...';
        displayMasterLoaResults(results);

        document.getElementById('results-section').style.display = 'block';
        document.getElementById('results-section').scrollIntoView({ behavior: 'smooth' });

        progressContainer.style.display = 'none';

    } catch (error) {
        console.error('Validation error:', error);
        alert('Error during validation: ' + error.message);
        progressContainer.style.display = 'none';
    } finally {
        validateBtn.disabled = false;
        btnText.style.display = 'inline';
        btnLoader.style.display = 'none';
    }
}

function displayMasterLoaResults(report) {
    // Overall score and status
    const overallScore = report.overall_score || 0;
    const overallStatus = report.overall_status || 'unknown';

    document.getElementById('overall-score').textContent = Math.round(overallScore);

    const scoreProgress = document.getElementById('score-progress');
    scoreProgress.setAttribute('stroke-dasharray', `${overallScore}, 100`);

    // Score description
    const scoreDesc = document.getElementById('score-description');
    scoreDesc.textContent = report.summary?.message || 'Validation complete';

    if (overallStatus === 'pass') {
        scoreDesc.className = 'score-excellent';
    } else {
        scoreDesc.className = 'score-poor';
    }

    // Display summary metrics
    const summary = report.summary || {};

    // Map validation results to UI cards
    if (summary.validation_scores) {
        // Placement
        if ('placement' in summary.validation_scores) {
            document.getElementById('text-score').textContent = Math.round(summary.validation_scores.placement) + '%';
            document.getElementById('text-similarity').textContent = 'Placement Score';
            document.getElementById('text-differences').textContent = report.issues_by_severity?.high || '0';
        }

        // Character/Line Spacing
        if ('character_spacing' in summary.validation_scores || 'line_spacing' in summary.validation_scores) {
            const spacingScore = summary.validation_scores.character_spacing || summary.validation_scores.line_spacing || 0;
            document.getElementById('image-score').textContent = Math.round(spacingScore) + '%';
            document.getElementById('image-ssim').textContent = 'Spacing Score';
            document.getElementById('image-diff').textContent = report.issues_by_severity?.medium || '0';
        }

        // Font Scaling
        if ('font_scaling' in summary.validation_scores) {
            document.getElementById('font-score').textContent = Math.round(summary.validation_scores.font_scaling) + '%';
            document.getElementById('font-match').textContent = 'Font Scaling';
            document.getElementById('font-common').textContent = report.total_issues || '0';
        }

        // Justification
        if ('justification' in summary.validation_scores) {
            document.getElementById('alignment-score').textContent = Math.round(summary.validation_scores.justification) + '%';
            document.getElementById('alignment-value').textContent = 'Justification';
            document.getElementById('alignment-issues').textContent = summary.critical_issues || '0';
        }

        // Field Rules
        if ('field_rules' in summary.validation_scores) {
            document.getElementById('spacing-score').textContent = Math.round(summary.validation_scores.field_rules) + '%';
            document.getElementById('spacing-consistency').textContent = 'Field Rules';
            document.getElementById('spacing-violations').textContent = summary.warnings || '0';
        }

        // Overall Issues
        document.getElementById('scaling-score').textContent = report.total_issues || '0';
        document.getElementById('scaling-value').textContent = 'Total Issues';
        document.getElementById('scaling-issues').textContent = `${report.issues_by_severity?.high || 0} critical`;
    }

    // Log full report for inspection
    // Make cards clickable for details
    makeCardsClickable(report);

    // Setup Export Buttons
    setupExportButtons(report.report_id);
}


// ===== INTERACTIVE DETAILS & EXPORT =====

function makeCardsClickable(report) {
    const validations = report.detailed_validations || {};
    const fieldResults = report.field_results || [];

    // 1. Placement Card (Text Score)
    const textCard = document.getElementById('text-score').closest('.result-card');
    textCard.onclick = () => {
        const issues = filterIssuesByCategory(fieldResults, 'placement');
        openIssueModal('Placement Validation', issues, 'Check element positions against Master (±1.0pt)');
    };

    // 2. Spacing Card (Image Score)
    const imageCard = document.getElementById('image-score').closest('.result-card');
    imageCard.onclick = () => {
        const issues = filterIssuesByCategory(fieldResults, ['line_spacing', 'character_spacing']);
        openIssueModal('Spacing Validation', issues, 'Check line & character spacing consistency');
    };

    // 3. Font Card
    const fontCard = document.getElementById('font-score').closest('.result-card');
    fontCard.onclick = () => {
        const issues = filterIssuesByCategory(fieldResults, 'font_scaling');
        openIssueModal('Font Scaling Validation', issues, 'Check font size scaling ratios');
    };

    // 4. Justification (Alignment Card)
    const alignCard = document.getElementById('alignment-score').closest('.result-card');
    alignCard.onclick = () => {
        const issues = filterIssuesByCategory(fieldResults, 'justification');
        openIssueModal('Justification Validation', issues, 'Check text alignment rules (Center, Left, Right)');
    };

    // 5. Field Rules (Spacing Card)
    const ruleCard = document.getElementById('spacing-score').closest('.result-card');
    ruleCard.onclick = () => {
        const issues = filterIssuesByCategory(fieldResults, 'field_rules');
        openIssueModal('Field Rules Validation', issues, 'Check specific formatting rules (Uppercase, Overflow)');
    };

    // 6. Total Issues (Scaling Card)
    const totalCard = document.getElementById('scaling-score').closest('.result-card');
    totalCard.onclick = () => {
        // Show all issues sorted by severity
        openIssueModal('All Validation Issues', fieldResults, 'Overview of all detected discrepancies');
    };
}

function filterIssuesByCategory(fieldResults, categories) {
    // Determine target categories
    const targets = Array.isArray(categories) ? categories : [categories];

    // Filter issues within fields
    const filteredFields = [];

    fieldResults.forEach(field => {
        const matchingIssues = field.issues.filter(issue => {
            // Check if issue validation_category matches any target
            // Note: issue.validation_category might need to be added in backend if not present
            // For now, we infer based on issue_type keys or we can filter blindly if validation_category is missing

            // Simple mapping for now based on issue types
            const type = issue.issue_type || '';
            if (targets.includes('placement') && type.includes('placement')) return true;
            if (targets.includes('line_spacing') && type.includes('line_spacing')) return true;
            if (targets.includes('character_spacing') && type.includes('character')) return true;
            if (targets.includes('font_scaling') && type.includes('scaling')) return true;
            if (targets.includes('justification') && type.includes('justification')) return true;
            if (targets.includes('field_rules') && (type.includes('uppercase') || type.includes('overflow'))) return true;

            return false;
        });

        if (matchingIssues.length > 0) {
            filteredFields.push({
                ...field,
                issues: matchingIssues
            });
        }
    });

    return filteredFields;
}

function openIssueModal(title, fieldResults, description) {
    const modal = document.getElementById('issue-details-modal');
    const modalTitle = document.getElementById('modal-title');
    const modalBody = document.getElementById('modal-body');
    const closeBtn = document.querySelector('.close-modal');

    modalTitle.textContent = title;

    // Close handler
    closeBtn.onclick = () => modal.style.display = 'none';
    window.onclick = (event) => {
        if (event.target == modal) modal.style.display = 'none';
    };

    // Build content
    let html = `<p style="margin-bottom: 20px; font-style: italic;">${description}</p>`;

    if (fieldResults.length === 0) {
        html += `<div style="text-align: center; padding: 40px; color: #10b981;">
                    <h3>✅ No Issues Found</h3>
                    <p>This validation category passed all checks.</p>
                 </div>`;
    } else {
        fieldResults.forEach(field => {
            html += `
                <div class="issue-group">
                    <h3>
                        <span>${field.field_name}</span>
                        <span style="font-size: 0.8em; opacity: 0.7;">${field.field_text || ''}</span>
                    </h3>
                    <ul class="issue-list">
            `;

            field.issues.forEach(issue => {
                html += `
                    <li class="issue-item">
                        <div class="issue-severity ${issue.severity}">
                            ${issue.severity}
                        </div>
                        <div class="issue-content">
                            <h4>${formatIssueType(issue.issue_type)}</h4>
                            <p><strong>Expected:</strong> ${issue.expected_behavior}</p>
                            <p><strong>Actual:</strong> ${issue.actual_behavior}</p>
                        </div>
                    </li>
                `;
            });

            html += `</ul></div>`;
        });
    }

    modalBody.innerHTML = html;
    modal.style.display = 'block';
}

function formatIssueType(type) {
    return type.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
}

function setupExportButtons(jobId) {
    const exportDocx = document.getElementById('export-docx-btn');
    const exportHtml = document.getElementById('export-btn'); // Reused existing ID for HTML

    if (exportDocx) {
        exportDocx.onclick = () => {
            window.location.href = `${API_BASE_URL}/validation-report/${jobId}/export/docx`;
        };
    }

    if (exportHtml) {
        exportHtml.onclick = () => {
            window.location.href = `${API_BASE_URL}/validation-report/${jobId}/export/html`;
        };
    }
}
