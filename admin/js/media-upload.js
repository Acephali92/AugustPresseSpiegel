/**
 * August PresseSpiegel CMS - Media Upload Manager
 *
 * Handles drag & drop file uploads with progress tracking,
 * multiple file support, and client-side validation.
 */

class MediaUploadManager {
    constructor(options = {}) {
        this.dropZone = null;
        this.fileInput = null;
        this.progressContainer = null;

        // Callbacks
        this.onUploadComplete = options.onUploadComplete || (() => {});
        this.onUploadStart = options.onUploadStart || (() => {});

        // Configuration
        this.maxFileSize = options.maxFileSize || 10 * 1024 * 1024; // 10MB
        this.allowedTypes = options.allowedTypes || [
            'image/png',
            'image/jpeg',
            'image/gif',
            'image/webp',
            'image/svg+xml'
        ];

        // Track ongoing uploads
        this.uploads = new Map();
        this.uploadCount = 0;

        // Batch tracking
        this.batchStats = {
            total: 0,
            completed: 0,
            failed: 0,
            duplicates: 0
        };
    }

    /**
     * Initialize the upload manager
     */
    init(dropZoneId, fileInputId, progressContainerId) {
        this.dropZone = document.getElementById(dropZoneId);
        this.fileInput = document.getElementById(fileInputId);
        this.progressContainer = document.getElementById(progressContainerId);

        if (this.dropZone) {
            this.setupDropZone();
        }

        if (this.fileInput) {
            this.setupFileInput();
        }
    }

    /**
     * Setup drag & drop event handlers
     */
    setupDropZone() {
        // Prevent default drag behaviors on document
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            this.dropZone.addEventListener(eventName, this.preventDefaults.bind(this), false);
        });

        // Prevent default on body to avoid browser opening file
        document.body.addEventListener('dragover', this.preventDefaults.bind(this), false);
        document.body.addEventListener('drop', this.preventDefaults.bind(this), false);

        // Highlight drop zone on drag
        this.dropZone.addEventListener('dragenter', this.handleDragEnter.bind(this), false);
        this.dropZone.addEventListener('dragover', this.handleDragOver.bind(this), false);
        this.dropZone.addEventListener('dragleave', this.handleDragLeave.bind(this), false);

        // Handle dropped files
        this.dropZone.addEventListener('drop', this.handleDrop.bind(this), false);

        // Click to open file picker
        this.dropZone.addEventListener('click', () => {
            if (this.fileInput) {
                this.fileInput.click();
            }
        });
    }

    /**
     * Setup file input change handler
     */
    setupFileInput() {
        this.fileInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files.length > 0) {
                this.handleFiles(e.target.files);
                // Reset input so same file can be selected again
                e.target.value = '';
            }
        });
    }

    /**
     * Prevent default event behavior
     */
    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    /**
     * Handle drag enter
     */
    handleDragEnter(e) {
        this.highlight();
    }

    /**
     * Handle drag over
     */
    handleDragOver(e) {
        this.highlight();
    }

    /**
     * Handle drag leave
     */
    handleDragLeave(e) {
        // Only unhighlight if we're leaving the drop zone entirely
        const rect = this.dropZone.getBoundingClientRect();
        const x = e.clientX;
        const y = e.clientY;

        if (x < rect.left || x >= rect.right || y < rect.top || y >= rect.bottom) {
            this.unhighlight();
        }
    }

    /**
     * Highlight drop zone
     */
    highlight() {
        this.dropZone.classList.add('drop-zone--active');
    }

    /**
     * Remove drop zone highlight
     */
    unhighlight() {
        this.dropZone.classList.remove('drop-zone--active');
    }

    /**
     * Handle dropped files
     */
    handleDrop(e) {
        this.unhighlight();

        const dt = e.dataTransfer;
        if (dt && dt.files && dt.files.length > 0) {
            this.handleFiles(dt.files);
        }
    }

    /**
     * Process files for upload
     */
    async handleFiles(fileList) {
        const files = Array.from(fileList);
        const validFiles = this.validateFiles(files);

        if (validFiles.length === 0) {
            return;
        }

        // Reset batch stats
        this.batchStats = {
            total: validFiles.length,
            completed: 0,
            failed: 0,
            duplicates: 0
        };

        // Show progress container
        if (this.progressContainer) {
            this.progressContainer.classList.remove('hidden');
            // Show batch header if multiple files
            if (validFiles.length > 1) {
                this.createBatchHeader();
            }
        }

        this.onUploadStart();

        // Check and upload each file (with duplicate detection)
        const uploadPromises = validFiles.map(file => this.checkAndUploadFile(file));

        try {
            const results = await Promise.allSettled(uploadPromises);

            const successful = results.filter(r =>
                r.status === 'fulfilled' && r.value && !r.value.duplicate
            ).length;
            const duplicates = this.batchStats.duplicates;
            const failed = results.filter(r => r.status === 'rejected').length;

            if (successful > 0 || duplicates > 0) {
                let message = '';
                if (successful > 0) {
                    message = successful === 1
                        ? 'Datei erfolgreich hochgeladen'
                        : `${successful} Dateien erfolgreich hochgeladen`;
                }
                if (duplicates > 0) {
                    const dupMsg = duplicates === 1
                        ? '1 Duplikat erkannt'
                        : `${duplicates} Duplikate erkannt`;
                    message = message ? `${message}, ${dupMsg}` : dupMsg;
                }
                utils.showAlert(message);
                this.onUploadComplete();
            }

            if (failed > 0) {
                const message = failed === 1
                    ? '1 Datei fehlgeschlagen'
                    : `${failed} Dateien fehlgeschlagen`;
                utils.showAlert(message, 'error');
            }
        } finally {
            // Clear completed uploads after delay
            setTimeout(() => this.clearCompletedUploads(), 2000);
        }
    }

    /**
     * Create batch progress header
     */
    createBatchHeader() {
        // Remove existing header if any
        const existing = this.progressContainer.querySelector('.batch-header');
        if (existing) existing.remove();

        const header = document.createElement('div');
        header.className = 'batch-header';
        header.innerHTML = `
            <span class="batch-progress-text">
                Hochladen: <span id="batch-completed">0</span> von ${this.batchStats.total}
            </span>
            <div class="batch-progress-bar">
                <div class="batch-progress-fill" style="width: 0%"></div>
            </div>
        `;
        this.progressContainer.prepend(header);
    }

    /**
     * Update batch progress header
     */
    updateBatchProgress() {
        const completedEl = document.getElementById('batch-completed');
        const fillEl = this.progressContainer?.querySelector('.batch-progress-fill');

        if (completedEl) {
            completedEl.textContent = this.batchStats.completed;
        }
        if (fillEl && this.batchStats.total > 0) {
            const percent = Math.round((this.batchStats.completed / this.batchStats.total) * 100);
            fillEl.style.width = `${percent}%`;
        }
    }

    /**
     * Check for duplicate and upload file
     */
    async checkAndUploadFile(file) {
        const uploadId = this.generateUploadId();
        this.createProgressItem(uploadId, file, 'checking');

        try {
            // Show checking state
            this.updateProgressText(uploadId, 'Prüfe auf Duplikate...');

            // Compute hash client-side
            const sha256 = await computeFileSHA256(file);

            // Check with server
            const duplicateCheck = await api.checkDuplicate(sha256);

            if (duplicateCheck.is_duplicate && duplicateCheck.existing_media) {
                // Mark as duplicate
                this.markDuplicate(uploadId, duplicateCheck.existing_media);
                this.batchStats.duplicates++;
                this.batchStats.completed++;
                this.updateBatchProgress();
                return { duplicate: true, existing: duplicateCheck.existing_media };
            }

            // No duplicate, proceed with upload
            return await this.uploadFileWithId(file, uploadId);
        } catch (error) {
            this.markComplete(uploadId, false, error.message || 'Fehler bei Prüfung');
            this.batchStats.failed++;
            this.batchStats.completed++;
            this.updateBatchProgress();
            throw error;
        }
    }

    /**
     * Mark upload as duplicate (file already exists)
     */
    markDuplicate(uploadId, existingMedia) {
        const item = document.getElementById(uploadId);
        if (!item) return;

        // Update UI for duplicate state
        item.classList.add('upload-item--duplicate');

        // Hide progress bar, show duplicate info
        const progressBar = item.querySelector('.upload-progress-bar');
        if (progressBar) {
            progressBar.style.display = 'none';
        }

        const text = item.querySelector('.upload-progress-text');
        if (text) {
            text.innerHTML = `
                <span class="duplicate-message">Diese Datei existiert bereits</span>
                <a href="#" class="duplicate-link" data-media-id="${existingMedia.id}">Anzeigen</a>
            `;
        }

        // Add click handler for the link
        const link = item.querySelector('.duplicate-link');
        if (link) {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                // If mediaPage exists, open the media detail
                if (typeof mediaPage !== 'undefined' && mediaPage.selectItem) {
                    mediaPage.selectItem(existingMedia.id);
                }
            });
        }

        // Remove cancel button
        const cancelBtn = item.querySelector('.upload-cancel-btn');
        if (cancelBtn) {
            cancelBtn.remove();
        }
    }

    /**
     * Update progress text
     */
    updateProgressText(uploadId, text) {
        const item = document.getElementById(uploadId);
        if (!item) return;

        const textEl = item.querySelector('.upload-progress-text');
        if (textEl) {
            textEl.textContent = text;
        }
    }

    /**
     * Validate files before upload
     */
    validateFiles(files) {
        const valid = [];

        for (const file of files) {
            // Check file type
            if (!this.allowedTypes.includes(file.type)) {
                utils.showAlert(`${file.name}: Dateityp nicht erlaubt`, 'error');
                continue;
            }

            // Check file size
            if (file.size > this.maxFileSize) {
                const maxSizeStr = utils.formatFileSize(this.maxFileSize);
                utils.showAlert(`${file.name}: Datei zu groß (max ${maxSizeStr})`, 'error');
                continue;
            }

            // Check for empty file
            if (file.size === 0) {
                utils.showAlert(`${file.name}: Leere Datei`, 'error');
                continue;
            }

            valid.push(file);
        }

        return valid;
    }

    /**
     * Upload a single file with progress tracking (standalone, creates own progress item)
     */
    async uploadFile(file) {
        const uploadId = this.generateUploadId();
        this.createProgressItem(uploadId, file);
        return this.uploadFileWithId(file, uploadId);
    }

    /**
     * Upload a single file with progress tracking using existing uploadId
     */
    async uploadFileWithId(file, uploadId) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            const formData = new FormData();
            formData.append('file', file);
            formData.append('alt_text', '');
            formData.append('caption', '');

            // Store XHR for potential cancellation
            this.uploads.set(uploadId, xhr);

            // Track upload progress
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable) {
                    const percent = Math.round((e.loaded / e.total) * 100);
                    this.updateProgress(uploadId, percent);
                }
            });

            // Handle completion
            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    this.markComplete(uploadId, true);
                    try {
                        const result = JSON.parse(xhr.responseText);
                        resolve(result);
                    } catch {
                        resolve(null);
                    }
                } else {
                    let errorMessage = 'Upload fehlgeschlagen';
                    try {
                        const error = JSON.parse(xhr.responseText);
                        errorMessage = error.detail || errorMessage;
                    } catch {
                        // Use default error message
                    }
                    this.markComplete(uploadId, false, errorMessage);
                    reject(new Error(errorMessage));
                }
            });

            // Handle errors
            xhr.addEventListener('error', () => {
                this.markComplete(uploadId, false, 'Netzwerkfehler');
                reject(new Error('Network error'));
            });

            // Handle abort
            xhr.addEventListener('abort', () => {
                this.markComplete(uploadId, false, 'Abgebrochen');
                reject(new Error('Upload cancelled'));
            });

            // Send request
            xhr.open('POST', '/api/media/upload');
            const token = localStorage.getItem('access_token');
            if (token) {
                xhr.setRequestHeader('Authorization', `Bearer ${token}`);
            }
            xhr.send(formData);
        });
    }

    /**
     * Generate unique upload ID
     */
    generateUploadId() {
        return `upload-${++this.uploadCount}-${Date.now()}`;
    }

    /**
     * Create progress item in UI
     */
    createProgressItem(uploadId, file) {
        if (!this.progressContainer) return;

        const item = document.createElement('div');
        item.id = uploadId;
        item.className = 'upload-item';
        item.innerHTML = `
            <div class="upload-item-preview">
                <svg class="upload-preview-placeholder" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <rect x="3" y="3" width="18" height="18" rx="2" ry="2"/>
                    <circle cx="8.5" cy="8.5" r="1.5"/>
                    <polyline points="21 15 16 10 5 21"/>
                </svg>
            </div>
            <div class="upload-item-info">
                <div class="upload-item-name">${utils.escapeHtml(file.name)}</div>
                <div class="upload-item-size">${utils.formatFileSize(file.size)}</div>
                <div class="upload-progress-bar">
                    <div class="upload-progress-fill" style="width: 0%"></div>
                </div>
                <div class="upload-progress-text">0%</div>
            </div>
            <button type="button" class="upload-cancel-btn" data-upload-id="${uploadId}" title="Abbrechen">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </button>
        `;

        // Show preview if image
        if (file.type.startsWith('image/') && file.type !== 'image/svg+xml') {
            const reader = new FileReader();
            reader.onload = (e) => {
                const preview = item.querySelector('.upload-item-preview');
                preview.innerHTML = `<img src="${e.target.result}" alt="" class="upload-preview-img">`;
            };
            reader.readAsDataURL(file);
        }

        // Cancel button handler
        const cancelBtn = item.querySelector('.upload-cancel-btn');
        cancelBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this.cancelUpload(uploadId);
        });

        this.progressContainer.appendChild(item);
    }

    /**
     * Update progress for an upload
     */
    updateProgress(uploadId, percent) {
        const item = document.getElementById(uploadId);
        if (!item) return;

        const fill = item.querySelector('.upload-progress-fill');
        const text = item.querySelector('.upload-progress-text');

        if (fill) {
            fill.style.width = `${percent}%`;
        }
        if (text) {
            text.textContent = `${percent}%`;
        }
    }

    /**
     * Mark upload as complete
     */
    markComplete(uploadId, success, errorMessage = '') {
        const item = document.getElementById(uploadId);
        if (!item) return;

        // Remove from active uploads
        this.uploads.delete(uploadId);

        // Update UI
        item.classList.add(success ? 'upload-item--success' : 'upload-item--error');

        const text = item.querySelector('.upload-progress-text');
        if (text) {
            text.textContent = success ? 'Fertig' : errorMessage;
        }

        // Remove cancel button
        const cancelBtn = item.querySelector('.upload-cancel-btn');
        if (cancelBtn) {
            cancelBtn.remove();
        }

        // Update batch progress
        this.batchStats.completed++;
        if (!success) {
            this.batchStats.failed++;
        }
        this.updateBatchProgress();
    }

    /**
     * Cancel an upload
     */
    cancelUpload(uploadId) {
        const xhr = this.uploads.get(uploadId);
        if (xhr) {
            xhr.abort();
            this.uploads.delete(uploadId);
        }

        const item = document.getElementById(uploadId);
        if (item) {
            item.remove();
        }

        // Hide progress container if empty
        this.checkProgressContainer();
    }

    /**
     * Clear completed uploads
     */
    clearCompletedUploads() {
        if (!this.progressContainer) return;

        // Clear batch header
        const batchHeader = this.progressContainer.querySelector('.batch-header');
        if (batchHeader) {
            batchHeader.style.opacity = '0';
            batchHeader.style.transition = 'opacity 0.3s ease';
            setTimeout(() => batchHeader.remove(), 300);
        }

        // Clear all completed items (success, error, and duplicates)
        const completedItems = this.progressContainer.querySelectorAll(
            '.upload-item--success, .upload-item--error, .upload-item--duplicate'
        );

        completedItems.forEach(item => {
            item.style.opacity = '0';
            item.style.transition = 'opacity 0.3s ease';
            setTimeout(() => item.remove(), 300);
        });

        // Hide container after animation
        setTimeout(() => this.checkProgressContainer(), 350);
    }

    /**
     * Check if progress container should be hidden
     */
    checkProgressContainer() {
        if (!this.progressContainer) return;

        // Only count actual upload items, not the batch header
        const uploadItems = this.progressContainer.querySelectorAll('.upload-item');
        if (uploadItems.length === 0) {
            this.progressContainer.classList.add('hidden');
            // Also remove batch header if present
            const batchHeader = this.progressContainer.querySelector('.batch-header');
            if (batchHeader) {
                batchHeader.remove();
            }
        }
    }

    /**
     * Check if any uploads are in progress
     */
    hasActiveUploads() {
        return this.uploads.size > 0;
    }
}

/**
 * Compute SHA256 hash of a file (for duplicate detection)
 */
async function computeFileSHA256(file) {
    const buffer = await file.arrayBuffer();
    const hashBuffer = await crypto.subtle.digest('SHA-256', buffer);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray.map(b => b.toString(16).padStart(2, '0')).join('');
}

// Export for use
window.MediaUploadManager = MediaUploadManager;
window.computeFileSHA256 = computeFileSHA256;
